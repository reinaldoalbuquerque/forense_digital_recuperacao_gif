#!/usr/bin/env python3
"""Prepara amostras GIF para o treino do Dejavu Forensics.

Aceita um .zip ou uma pasta (recursiva), do jeito que vierem, e produz:

  <saida>/treino/<sha256>.gif     GIFs validos e unicos (80%)
  <saida>/teste/<sha256>.gif      GIFs validos e unicos (20%)
  <saida>/manifesto.csv           uma linha por arquivo recebido
  <saida>/resumo.json             contagens e lacunas da base
  <saida>/resumo.md               o mesmo, legivel

Regras que importam para o experimento:

- Validacao estrutural com ``formats.gif_end()`` (o mesmo parser do
  carver): truncado, cabecalho falso e nao-GIF sao rejeitados e listados
  no manifesto, nao entram no treino.
- Bytes depois do trailer 0x3B sao aparados; o hash e o do GIF canonico.
- Deduplicacao por SHA-256 do conteudo canonico.
- Divisao treino/teste POR ARQUIVO (hash deterministico), nunca por
  cluster: nenhum GIF rende clusters dos dois lados. E a correcao do
  vazamento apontado no LEIA-ME_GIF.md para a classe nova.
- Estatisticas de cobertura: 87a/89a, estatico/animado, transparencia,
  entrelacamento e faixas de tamanho em clusters de 4096, com a
  estimativa de clusters head/foot/body que o corpus geraria.

Uso:
    python preparar_amostras_gif.py amostras.zip
    python preparar_amostras_gif.py pasta_de_gifs -o amostras_preparadas
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import struct
import sys
import zipfile
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dejavu_forensics import formats  # noqa: E402

CLUSTER = 4096
META_MINIMA = 300
META_IDEAL = 1000


def _sub_blocks(data: bytes, i: int) -> int | None:
    while True:
        if i >= len(data):
            return None
        n = data[i]
        i += 1
        if n == 0:
            return i
        i += n
        if i > len(data):
            return None


def gif_info(data: bytes) -> dict | None:
    """Quadros, transparencia e entrelacamento, percorrendo os blocos.

    Espelha o percurso de formats.gif_end(); devolve None se a estrutura
    nao fecha (o chamador ja validou com gif_end, entao e so defesa).
    """
    if data[:6] not in (b"GIF87a", b"GIF89a") or len(data) < 13:
        return None
    largura, altura = struct.unpack_from("<HH", data, 6)
    packed = data[10]
    i = 13
    if packed & 0x80:
        i += 3 * (2 ** ((packed & 0x07) + 1))
    quadros = 0
    transparencia = False
    entrelacado = False
    while i < len(data):
        marcador = data[i]
        i += 1
        if marcador == 0x3B:
            if not quadros:
                return None
            return {"largura": largura, "altura": altura, "quadros": quadros,
                    "transparencia": transparencia, "entrelacado": entrelacado}
        if marcador == 0x21:  # extensao
            if i >= len(data):
                return None
            rotulo = data[i]
            i += 1
            # Graphic Control Extension: 1o sub-bloco comeca pelo packed
            # field, cujo bit 0 indica cor transparente.
            if rotulo == 0xF9 and i + 1 < len(data) and data[i] >= 1:
                if data[i + 1] & 0x01:
                    transparencia = True
            i = _sub_blocks(data, i)
            if i is None:
                return None
            continue
        if marcador != 0x2C or i + 9 > len(data):
            return None
        packed_img = data[i + 8]
        if packed_img & 0x40:
            entrelacado = True
        i += 9
        if packed_img & 0x80:
            i += 3 * (2 ** ((packed_img & 0x07) + 1))
        if i >= len(data):
            return None
        i = _sub_blocks(data, i + 1)  # +1: tamanho minimo do codigo LZW
        if i is None:
            return None
        quadros += 1
    return None


def faixa_tamanho(n: int) -> str:
    if n < CLUSTER:
        return "<1 cluster"
    if n < 4 * CLUSTER:
        return "1-4 clusters"
    if n < 16 * CLUSTER:
        return "4-16 clusters"
    if n < 64 * CLUSTER:
        return "16-64 clusters"
    return ">64 clusters"


def clusters_estimados(n: int) -> tuple[int, int, int]:
    """(head, foot, body) como corpus._clusters_of() geraria."""
    total = n // CLUSTER
    body = min(3, total - 1) if total > 2 else 0
    return 1, 1, body


def ler_entradas(origem: str) -> list[tuple[str, bytes]]:
    """(nome, conteudo) de um zip ou pasta, sem extrair nada para o disco."""
    entradas = []
    if os.path.isdir(origem):
        for raiz, _dirs, arquivos in os.walk(origem):
            for nome in sorted(arquivos):
                caminho = os.path.join(raiz, nome)
                with open(caminho, "rb") as fh:
                    entradas.append((os.path.relpath(caminho, origem), fh.read()))
    elif zipfile.is_zipfile(origem):
        with zipfile.ZipFile(origem) as zf:
            for info in zf.infolist():
                if info.is_dir() or "__MACOSX" in info.filename:
                    continue
                entradas.append((info.filename, zf.read(info)))
    else:
        with open(origem, "rb") as fh:
            entradas.append((os.path.basename(origem), fh.read()))
    return entradas


def preparar(origem: str, saida: str) -> dict:
    entradas = ler_entradas(origem)
    os.makedirs(os.path.join(saida, "treino"), exist_ok=True)
    os.makedirs(os.path.join(saida, "teste"), exist_ok=True)

    manifesto = []
    vistos: dict[str, str] = {}  # sha256 canonico -> primeiro nome
    validos = []
    rejeitados = Counter()

    for nome, data in entradas:
        linha = {"arquivo": nome, "tamanho_recebido": len(data),
                 "sha256": "", "versao": "", "quadros": "", "largura": "",
                 "altura": "", "transparencia": "", "entrelacado": "",
                 "bytes_aparados": 0, "destino": "", "motivo": ""}
        if len(data) > 128 << 20:  # teto do carver para GIF
            linha["destino"] = "rejeitado"
            linha["motivo"] = "acima do teto de 128 MiB do carver"
            rejeitados[linha["motivo"]] += 1
            manifesto.append(linha)
            continue
        fim = formats.gif_end(data)
        if fim is None:
            linha["destino"] = "rejeitado"
            linha["motivo"] = ("nao e GIF" if data[:6] not in (b"GIF87a", b"GIF89a")
                               else "GIF truncado ou estrutura invalida")
            rejeitados[linha["motivo"]] += 1
            manifesto.append(linha)
            continue

        canonico = data[:fim]
        sha = hashlib.sha256(canonico).hexdigest()
        info = gif_info(canonico) or {}
        linha.update({
            "sha256": sha,
            "versao": canonico[:6].decode("ascii"),
            "quadros": info.get("quadros", ""),
            "largura": info.get("largura", ""),
            "altura": info.get("altura", ""),
            "transparencia": info.get("transparencia", ""),
            "entrelacado": info.get("entrelacado", ""),
            "bytes_aparados": len(data) - fim,
        })
        if sha in vistos:
            linha["destino"] = "duplicado"
            linha["motivo"] = f"mesmo conteudo de {vistos[sha]}"
            rejeitados["duplicado exato"] += 1
            manifesto.append(linha)
            continue
        vistos[sha] = nome

        # 80/20 deterministico pelo hash: o mesmo GIF cai sempre do mesmo
        # lado, em qualquer maquina, sem sorteio para vazar entre treino
        # e teste.
        lado = "teste" if int(sha[:8], 16) % 10 < 2 else "treino"
        linha["destino"] = lado
        with open(os.path.join(saida, lado, sha + ".gif"), "wb") as fh:
            fh.write(canonico)
        manifesto.append(linha)
        validos.append({**linha, "tamanho": fim})

    resumo = resumir(validos, len(entradas), rejeitados)
    escrever_saidas(saida, manifesto, resumo)
    return resumo


def resumir(validos: list[dict], recebidos: int, rejeitados: Counter) -> dict:
    n = len(validos)
    head = sum(clusters_estimados(v["tamanho"])[0] for v in validos)
    foot = sum(clusters_estimados(v["tamanho"])[1] for v in validos)
    body = sum(clusters_estimados(v["tamanho"])[2] for v in validos)
    resumo = {
        "recebidos": recebidos,
        "validos_unicos": n,
        "treino": sum(1 for v in validos if v["destino"] == "treino"),
        "teste": sum(1 for v in validos if v["destino"] == "teste"),
        "rejeitados": dict(rejeitados),
        "versoes": dict(Counter(v["versao"] for v in validos)),
        "animados": sum(1 for v in validos if (v["quadros"] or 0) > 1),
        "estaticos": sum(1 for v in validos if (v["quadros"] or 0) == 1),
        "com_transparencia": sum(1 for v in validos if v["transparencia"]),
        "entrelacados": sum(1 for v in validos if v["entrelacado"]),
        "faixas_tamanho": dict(Counter(faixa_tamanho(v["tamanho"]) for v in validos)),
        "clusters_estimados": {"head": head, "foot": foot, "body": body},
        "menores_64_bytes": sum(1 for v in validos if v["tamanho"] < 64),
        "lacunas": [],
    }
    lacunas = resumo["lacunas"]
    if n < META_MINIMA:
        lacunas.append(f"so {n} GIFs validos unicos; {META_MINIMA} e o minimo "
                       f"para o primeiro treino e {META_IDEAL} o ideal")
    elif n < META_IDEAL:
        lacunas.append(f"{n} GIFs validos unicos: da para o primeiro treino, "
                       f"mas abaixo dos {META_IDEAL} das outras classes")
    if n and resumo["animados"] == 0:
        lacunas.append("nenhum GIF animado: a classe nao aprende o caso animado")
    if n and resumo["estaticos"] == 0:
        lacunas.append("nenhum GIF estatico")
    if n and resumo["faixas_tamanho"].get(">64 clusters", 0) == 0 and body == 0:
        lacunas.append("nenhum GIF com clusters de corpo (todos <= 2 clusters): "
                       "o modelo body nao ve a classe nova")
    if resumo["menores_64_bytes"]:
        lacunas.append(f"{resumo['menores_64_bytes']} GIF(s) com menos de 64 bytes: "
                       "o corpus.build() ignora arquivos assim, entao eles nao "
                       "viram cluster de treino")
    if n and resumo["versoes"].get("GIF87a", 0) == 0:
        lacunas.append("nenhum GIF87a (esperado ser raro, mas vale alguns)")
    return resumo


def escrever_saidas(saida: str, manifesto: list[dict], resumo: dict) -> None:
    campos = ["arquivo", "tamanho_recebido", "sha256", "versao", "quadros",
              "largura", "altura", "transparencia", "entrelacado",
              "bytes_aparados", "destino", "motivo"]
    with open(os.path.join(saida, "manifesto.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(manifesto)
    with open(os.path.join(saida, "resumo.json"), "w", encoding="utf-8") as fh:
        json.dump(resumo, fh, ensure_ascii=False, indent=2)

    linhas = [
        "# Amostras GIF preparadas",
        "",
        f"- Recebidos: {resumo['recebidos']}",
        f"- Validos e unicos: {resumo['validos_unicos']} "
        f"(treino {resumo['treino']}, teste {resumo['teste']}, "
        "divisao por arquivo via hash)",
        f"- Rejeitados: {resumo['rejeitados'] or 'nenhum'}",
        f"- Versoes: {resumo['versoes']}",
        f"- Animados: {resumo['animados']} | estaticos: {resumo['estaticos']} | "
        f"com transparencia: {resumo['com_transparencia']} | "
        f"entrelacados: {resumo['entrelacados']}",
        f"- Faixas de tamanho: {resumo['faixas_tamanho']}",
        f"- Clusters estimados para o corpus: {resumo['clusters_estimados']}",
        "",
        "## Lacunas",
        "",
    ]
    linhas += [f"- {lacuna}" for lacuna in resumo["lacunas"]] or ["- nenhuma"]
    linhas += [
        "",
        "Proximo passo: juntar `treino/` (e so ele) a base autoral ou aos",
        "clusters das outras classes, remontar com `base` e retreinar;",
        "`teste/` fica fora do treino para a validacao em imagem RAW.",
        "",
    ]
    with open(os.path.join(saida, "resumo.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(linhas))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("origem", help="zip ou pasta com as amostras")
    ap.add_argument("-o", "--saida", default="amostras_gif_preparadas")
    args = ap.parse_args()
    resumo = preparar(args.origem, args.saida)
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    print(f"\nSaida em {args.saida}/ (treino/, teste/, manifesto.csv, resumo.md)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
