#!/usr/bin/env python3
"""Mescla os clusters GIF (rotulo 17) ao clusters.npz das 16 classes originais.

Uso:
    python3 mesclar_clusters_gif.py dados/clusters.npz \
        --gif dados_gif/clusters.npz -o dados_com_gif

Gera <saida>/clusters.npz no mesmo formato de corpus.build(), pronto para
`treinar` e `cascata`. Os rotulos 1-16 nao mudam; GIF entra como 17.
Recusa mesclar se a base ja tiver rotulo 17 (evita duplicar a classe),
a menos que --forcar seja passado.
"""

from __future__ import annotations

import argparse
import collections
import os
import sys

import numpy as np

KEYS = ("head", "y_head", "foot", "y_foot", "body", "y_body")
GIF_LABEL = 17
SEED = 20261212


def load(path: str) -> dict:
    if not os.path.isfile(path):
        sys.exit(f"arquivo nao encontrado: {path}")
    d = np.load(path)
    missing = [k for k in KEYS if k not in d.files]
    if missing:
        sys.exit(f"{path}: faltam as chaves {missing} (tem {d.files})")
    out = {k: d[k] for k in KEYS}
    for part in ("head", "foot", "body"):
        x, y = out[part], out[f"y_{part}"]
        if x.ndim != 2 or x.shape[1] != 4096 or x.dtype != np.uint8:
            sys.exit(f"{path}: {part} deveria ser (n, 4096) uint8, veio {x.shape} {x.dtype}")
        if len(y) != len(x):
            sys.exit(f"{path}: y_{part} tem {len(y)} rotulos para {len(x)} clusters")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("base", help="clusters.npz das 16 classes originais")
    ap.add_argument("--gif", default="dados_gif/clusters.npz",
                    help="clusters.npz so de GIF (padrao: dados_gif/clusters.npz)")
    ap.add_argument("-o", "--saida", default="dados_com_gif",
                    help="pasta de saida (padrao: dados_com_gif)")
    ap.add_argument("--forcar", action="store_true",
                    help="mescla mesmo se a base ja tiver rotulo 17")
    args = ap.parse_args()

    base, gif = load(args.base), load(args.gif)

    gif_labels = set()
    for part in ("head", "foot", "body"):
        gif_labels |= set(gif[f"y_{part}"].tolist())
    if gif_labels != {GIF_LABEL}:
        sys.exit(f"{args.gif}: esperava so rotulo {GIF_LABEL}, achei {sorted(gif_labels)}")

    base_labels = set()
    for part in ("head", "foot", "body"):
        base_labels |= set(base[f"y_{part}"].tolist())
    if GIF_LABEL in base_labels and not args.forcar:
        sys.exit("a base ja tem rotulo 17 (GIF); mesclar de novo duplicaria a "
                 "classe. Use --forcar se for intencional.")

    rng = np.random.default_rng(SEED)
    merged = {}
    for part in ("head", "foot", "body"):
        x = np.concatenate([base[part], gif[part]])
        y = np.concatenate([base[f"y_{part}"].astype(np.int16),
                            gif[f"y_{part}"].astype(np.int16)])
        idx = rng.permutation(len(x))   # nao deixa o GIF todo no fim
        merged[part], merged[f"y_{part}"] = x[idx], y[idx]

    os.makedirs(args.saida, exist_ok=True)
    out = os.path.join(args.saida, "clusters.npz")
    np.savez_compressed(out, **merged)

    print(f"gravado: {out} ({os.path.getsize(out) / 1e6:.1f} MB)")
    for part in ("head", "foot", "body"):
        counts = collections.Counter(merged[f"y_{part}"].tolist())
        print(f"  {part}: {len(merged[part])} clusters, "
              f"{len(counts)} classes, GIF(17)={counts.get(GIF_LABEL, 0)}")
    print("proximo passo:")
    print(f"  python -m dejavu_forensics treinar --dados {args.saida} "
          "--modelos modelos --fex ext --modelo mlp --folds 10")
    print(f"  python -m dejavu_forensics cascata --dados {args.saida} "
          "--modelos modelos --parte header --epocas 8   # idem footer/body")


if __name__ == "__main__":
    main()
