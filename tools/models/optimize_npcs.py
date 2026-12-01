#!/usr/bin/env python3
"""Optimise les 6 personnages riggés (NPCS_AITBAHA.md §2.2, version Python sans Node.js).

    python tools/models/optimize_npcs.py

Pour chaque assets/models/raw/npcNN_rigged*.glb -> assets/models/npcNN.glb :
- texture PNG 1024 px -> WebP 512 px (extension EXT_texture_webp, lue par GLTFLoader de three.js) ;
- suppression de l'attribut TANGENT (pas de normal map : inutile) ;
- soudure des sommets identiques (le GLB Meshy a 3 sommets par triangle) : sans perte ;
- quantification : poids uint8 et UV uint16 normalisés (glTF de base), normales int8 (KHR_mesh_quantization) ;
- pas de simplification du maillage (tous < 15 000 triangles, cf. §8) ;
- animations : on garde le clip de marche de npc01 ; les « clip0 » d'une image des autres (= pose de repos) sont retirés.
Écrit aussi assets/models/npcs.js (base64) pour l'ouverture du jeu en file://.
"""
import base64
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "assets" / "models" / "raw"
OUT = ROOT / "assets" / "models"
TEX_SIZE, WEBP_Q = 512, 85
COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    d = path.read_bytes()
    clen = struct.unpack("<I", d[12:16])[0]
    gj = json.loads(d[20:20 + clen])
    blen = struct.unpack("<I", d[20 + clen:24 + clen])[0]
    return gj, d[28 + clen:28 + clen + blen]


def accessor_array(gj, binb, i):
    a = gj["accessors"][i]
    bv = gj["bufferViews"][a["bufferView"]]
    assert "byteStride" not in bv or bv["byteStride"] == np.dtype(COMP[a["componentType"]]).itemsize * NCOMP[a["type"]]
    n = NCOMP[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    arr = np.frombuffer(binb, dtype=COMP[a["componentType"]], count=a["count"] * n, offset=off)
    return arr.reshape(a["count"], n) if n > 1 else arr


class Writer:
    """Reconstruit un buffer binaire propre : une bufferView par accessor / image."""
    def __init__(self):
        self.chunks, self.size, self.views = [], 0, []

    def add(self, data: bytes, target=None):
        pad = (-self.size) % 4
        if pad:
            self.chunks.append(b"\0" * pad); self.size += pad
        view = {"buffer": 0, "byteOffset": self.size, "byteLength": len(data)}
        if target:
            view["target"] = target
        self.chunks.append(data); self.size += len(data)
        self.views.append(view)
        return len(self.views) - 1

    def blob(self):
        b = b"".join(self.chunks)
        return b + b"\0" * ((-len(b)) % 4)


def optimize(src: Path, dst: Path, keep_anim: bool):
    gj, binb = read_glb(src)
    w = Writer()
    new_acc = []

    def put_accessor(arr, template, target=None, ctype=None):
        a = {k: v for k, v in template.items() if k not in ("bufferView", "byteOffset")}
        if ctype:
            a["componentType"] = ctype
        a["bufferView"] = w.add(np.ascontiguousarray(arr).tobytes(), target)
        a["count"] = int(arr.shape[0])
        new_acc.append(a)
        return len(new_acc) - 1

    # ---- maillage : soudure des sommets, sans TANGENT, attributs quantifiés
    stats, quantized = {}, set()
    for mesh in gj["meshes"]:
        for prim in mesh["primitives"]:
            attrs = {k: v for k, v in prim["attributes"].items() if k != "TANGENT"}
            arrays = {k: accessor_array(gj, binb, v) for k, v in attrs.items()}
            nv = next(iter(arrays.values())).shape[0]
            rows = np.concatenate([arrays[k].reshape(nv, -1).view(np.uint8).reshape(nv, -1) for k in sorted(arrays)], axis=1)
            _, first, inverse = np.unique(np.ascontiguousarray(rows).view(np.dtype((np.void, rows.shape[1]))).ravel(),
                                          return_index=True, return_inverse=True)
            # garde l'ordre d'apparition (meilleure localité de cache que l'ordre trié)
            order = np.argsort(first)
            remap = np.empty_like(order); remap[order] = np.arange(len(order))
            keep = first[order]
            idx = remap[inverse.ravel()][accessor_array(gj, binb, prim["indices"]).astype(np.int64)]
            stats = {"verts_before": nv, "verts_after": len(keep)}
            new_attrs = {}
            for k, v in attrs.items():
                arr, tmpl = arrays[k][keep], dict(gj["accessors"][v])
                if k == "WEIGHTS_0":       # uint8 normalisé (glTF de base), somme exactement 255
                    q = np.floor(arr / np.maximum(arr.sum(1, keepdims=True), 1e-8) * 255 + 0.5).astype(np.int32)
                    q[np.arange(len(q)), q.argmax(1)] += 255 - q.sum(1)
                    tmpl.update(normalized=True); tmpl.pop("min", None); tmpl.pop("max", None)
                    new_attrs[k] = put_accessor(q.astype(np.uint8), tmpl, 34962, 5121)
                elif k == "TEXCOORD_0" and arr.min() >= 0 and arr.max() <= 1:   # uint16 normalisé (glTF de base)
                    tmpl.update(normalized=True); tmpl.pop("min", None); tmpl.pop("max", None)
                    new_attrs[k] = put_accessor(np.round(arr * 65535).astype(np.uint16), tmpl, 34962, 5123)
                elif k == "NORMAL":        # int8 normalisé + 1 octet de bourrage (KHR_mesh_quantization)
                    n = arr / np.maximum(np.linalg.norm(arr, axis=1, keepdims=True), 1e-8)
                    q = np.zeros((len(n), 4), np.int8); q[:, :3] = np.round(n * 127).astype(np.int8)
                    tmpl.update(normalized=True); tmpl.pop("min", None); tmpl.pop("max", None)
                    a = {kk: vv for kk, vv in tmpl.items() if kk not in ("bufferView", "byteOffset")}
                    a.update(componentType=5120, count=len(q))
                    a["bufferView"] = w.add(q.tobytes(), 34962)
                    w.views[a["bufferView"]]["byteStride"] = 4
                    new_acc.append(a); new_attrs[k] = len(new_acc) - 1
                    quantized.add("KHR_mesh_quantization")
                else:
                    new_attrs[k] = put_accessor(arr, tmpl, 34962)
            ctype = 5123 if len(keep) < 65536 else 5125
            iarr = idx.astype(np.uint16 if ctype == 5123 else np.uint32)
            tmpl = dict(gj["accessors"][prim["indices"]]); tmpl.pop("min", None); tmpl.pop("max", None)
            prim["indices"] = put_accessor(iarr, tmpl, 34963, ctype)
            prim["attributes"] = new_attrs

    # ---- skins
    for skin in gj.get("skins", []):
        if "inverseBindMatrices" in skin:
            i = skin["inverseBindMatrices"]
            skin["inverseBindMatrices"] = put_accessor(accessor_array(gj, binb, i), gj["accessors"][i])

    # ---- animations
    if keep_anim:
        for anim in gj.get("animations", []):
            cache = {}
            for s in anim["samplers"]:
                for key in ("input", "output"):
                    i = s[key]
                    if i not in cache:
                        cache[i] = put_accessor(accessor_array(gj, binb, i), gj["accessors"][i])
                    s[key] = cache[i]
    else:
        gj.pop("animations", None)

    # ---- textures : WebP 512 px
    tex_info = []
    new_images = []
    for im in gj.get("images", []):
        bv = gj["bufferViews"][im["bufferView"]]
        raw = binb[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        img = Image.open(io.BytesIO(raw))
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
        before = img.size
        img = img.resize((TEX_SIZE, TEX_SIZE), Image.LANCZOS)
        if img.mode == "RGBA" and img.getextrema()[3] == (255, 255):
            img = img.convert("RGB")       # alpha entièrement opaque : inutile
        out = io.BytesIO(); img.save(out, "WEBP", quality=WEBP_Q, method=6)
        new_images.append({"mimeType": "image/webp", "bufferView": w.add(out.getvalue())})
        tex_info.append(f"{before[0]}x{before[1]} PNG {bv['byteLength'] // 1024} Ko -> {TEX_SIZE} WebP {len(out.getvalue()) // 1024} Ko")
    gj["images"] = new_images
    for t in gj.get("textures", []):
        src = t.pop("source")
        t.setdefault("extensions", {})["EXT_texture_webp"] = {"source": src}
    for key in ("extensionsUsed", "extensionsRequired"):
        gj[key] = sorted(set(gj.get(key, [])) | {"EXT_texture_webp"} | quantized)

    gj["accessors"] = new_acc
    gj["bufferViews"] = w.views
    blob = w.blob()
    gj["buffers"] = [{"byteLength": len(blob)}]
    js = json.dumps(gj, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    dst.write_bytes(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(js), b"JSON") + js
                    + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    return stats, tex_info


def main():
    files = sorted(RAW.glob("npc*_rigged*.glb"))
    b64 = {}
    for f in files:
        nid = f.name[:5]                       # npc01 … npc06
        dst = OUT / f"{nid}.glb"
        st, tex = optimize(f, dst, keep_anim="walk" in f.name)
        size = dst.stat().st_size
        print(f"{f.name:<24} -> {dst.name}  {f.stat().st_size / 1e6:.2f} Mo -> {size / 1e6:.2f} Mo"
              f"{'  (> 1 Mo)' if size > 1_000_000 else ''}")
        print(f"   sommets {st['verts_before']} -> {st['verts_after']} ; texture {'; '.join(tex)}")
        b64[nid] = base64.b64encode(dst.read_bytes()).decode()
    js = "window.NPC_GLB_B64=" + json.dumps(b64, separators=(",", ":")) + ";\n"
    (OUT / "npcs.js").write_text(js, encoding="ascii")
    print(f"npcs.js : {len(js) / 1e6:.2f} Mo")


if __name__ == "__main__":
    main()
