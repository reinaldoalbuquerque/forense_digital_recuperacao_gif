#!/usr/bin/env python3
"""Valida o carving GIF na image.dd FAT32 real contra os 100 GIFs do Drive."""
import hashlib, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dejavu_forensics import formats

RAIZ = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(RAIZ, "validacao_fat32")
IMG = os.path.join(BASE, "image.dd")
PY = os.path.join(RAIZ, ".venv", "bin", "python")

verdade = {f["md5Checksum"]: f for f in
           json.load(open(os.path.join(BASE, "verdade_drive.json")))["files"]}

CONFIGS = [
    ("estrutura", ["--sem-ml"]),
    ("estrutura_remontar", ["--sem-ml", "--remontar"]),
    ("ml_completo", ["--modelos", "modelos_com_gif", "--remontar", "--resgatar"]),
]

resultados = []
for nome, extras in CONFIGS:
    saida = os.path.join(BASE, nome)
    t0 = time.time()
    cmd = [PY, "-m", "dejavu_forensics", "carve", IMG, "-o", saida,
           "-t", "GIF", "--cluster", "4096", "--offset", "8388608"] + extras
    print(" ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True)
    tempo = time.time() - t0
    print(r.stdout[-2000:], r.stderr[-500:], flush=True)
    recuperados = {}
    for arq in sorted(os.listdir(saida)):
        dados = open(os.path.join(saida, arq), "rb").read()
        recuperados[hashlib.md5(dados).hexdigest()] = (arq, dados)
    exatos = [h for h in verdade if h in recuperados]
    falsos = [(arq, len(d), formats.gif_estrito(d))
              for h, (arq, d) in recuperados.items() if h not in verdade]
    faltando = sorted(verdade[h]["name"] for h in verdade if h not in recuperados)
    resultados.append({
        "config": nome, "tempo_s": round(tempo, 1),
        "mb_por_s": round(os.path.getsize(IMG) / 1e6 / tempo, 1),
        "recuperados": len(recuperados), "exatos": len(exatos),
        "de": len(verdade), "falsos_positivos": len(falsos),
        "fp_por_gb": round(len(falsos) / (os.path.getsize(IMG) / 1e9), 2),
        "fp_detalhe": falsos[:50], "faltando": faltando,
        "stdout": r.stdout[-3000:],
    })
    print(nome, resultados[-1]["exatos"], "/", len(verdade),
          "FP", len(falsos), f"{tempo:.0f}s", flush=True)

with open(os.path.join(BASE, "resultados.json"), "w") as fh:
    json.dump(resultados, fh, indent=2, ensure_ascii=False)
linhas = ["# Validacao image.dd FAT32 real (4 GiB, cluster 4096)", "",
          "Verdade: 100 GIFs da pasta Mestrado > Gif (MD5 do Drive).", "",
          "| Config | Exatos | Recuperados | FP | FP/GB | Tempo s | MB/s |",
          "|---|---:|---:|---:|---:|---:|---:|"]
for r in resultados:
    linhas.append(f"| {r['config']} | {r['exatos']}/{r['de']} | "
                  f"{r['recuperados']} | {r['falsos_positivos']} | "
                  f"{r['fp_por_gb']} | {r['tempo_s']} | {r['mb_por_s']} |")
    if r["faltando"]:
        linhas += ["", f"## Faltando em {r['config']} ({len(r['faltando'])})", ""]
        linhas += [f"- {n}" for n in r["faltando"]]
with open(os.path.join(BASE, "relatorio.md"), "w") as fh:
    fh.write("\n".join(linhas) + "\n")
print("\n".join(linhas[:8]))
