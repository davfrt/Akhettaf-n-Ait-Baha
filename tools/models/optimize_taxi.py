#!/usr/bin/env python3
"""Prépare le taxi 3D (TEXTURES_AITBAHA.md §5b) et empaquette les assets pour une ouverture en file://.

    python tools/models/optimize_taxi.py

- Inspecte assets/models/raw/taxi_sam3d.glb (triangles, textures, taille).
- Cible : <= 20 000 triangles et < 2 Mo. Si c'est déjà le cas (c'est le cas du GLB Higgsfield : 15 888 triangles,
  1,6 Mo), le fichier est copié tel quel vers assets/models/taxi.glb (on garde ses métadonnées C2PA).
  Sinon on s'arrête : la simplification demande @gltf-transform/cli (Node.js), voir TEXTURES_AITBAHA.md.
- Écrit assets/models/taxi.js et assets/textures/textures.js (base64) : Chrome refuse en WebGL les images et
  les fetch en file://, ces deux scripts permettent de jouer en double-cliquant sur index.html.
"""
import base64
import json
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "assets" / "models" / "raw" / "taxi_sam3d.glb"
OUT = ROOT / "assets" / "models" / "taxi.glb"
TEX = ROOT / "assets" / "textures"
MAX_TRIS, MAX_BYTES = 20_000, 2 * 1024 * 1024


def inspect(path: Path):
    data = path.read_bytes()
    magic, _, length = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF", "not a GLB"
    clen, ctype = struct.unpack("<I4s", data[12:20])
    gj = json.loads(data[20:20 + clen])
    tris = 0
    for m in gj["meshes"]:
        for p in m["primitives"]:
            acc = gj["accessors"][p["indices"] if "indices" in p else p["attributes"]["POSITION"]]
            tris += acc["count"] // 3
    imgs = [(im.get("mimeType"), gj["bufferViews"][im["bufferView"]]["byteLength"]) for im in gj.get("images", [])]
    return tris, imgs, len(data)


def main():
    tris, imgs, size = inspect(RAW)
    print(f"[taxi] {RAW.name}: {tris} triangles, {size / 1024 / 1024:.2f} MB, images: "
          + ", ".join(f"{m} {b / 1024:.0f} KB" for m, b in imgs))
    if tris > MAX_TRIS or size > MAX_BYTES:
        print("[taxi] above target: simplify with `npx @gltf-transform/cli simplify` (Node.js required)", file=sys.stderr)
        sys.exit(1)
    shutil.copyfile(RAW, OUT)
    print(f"[taxi] within target -> copied to {OUT.relative_to(ROOT)}")
    (OUT.with_suffix(".js")).write_text(
        "window.TAXI_GLB_B64=" + json.dumps(base64.b64encode(OUT.read_bytes()).decode()) + ";\n", encoding="utf-8")

    tex = {p.stem: "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode()
           for p in sorted(TEX.glob("*.webp"))}
    (TEX / "textures.js").write_text("window.TEXTURE_DATA=" + json.dumps(tex) + ";\n", encoding="utf-8")
    print(f"[assets] textures.js: {len(tex)} textures, {(TEX / 'textures.js').stat().st_size / 1024 / 1024:.2f} MB; "
          f"taxi.js {(OUT.with_suffix('.js')).stat().st_size / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    main()
