#!/usr/bin/env python3
"""Inspecte les 6 personnages riggés (NPCS_AITBAHA.md §2.1) et compare leurs squelettes.

    python tools/models/inspect_npcs.py

Lit l'en-tête JSON de chaque assets/models/raw/npcNN_rigged*.glb (sans Node.js : pas de @gltf-transform ici)
et affiche triangles, textures, skins, articulations et animations. Écrit tools/models/npc_skeletons.txt :
les noms d'articulations des six squelettes et leur comparaison (décide du partage du clip de marche, §3.1).
"""
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "assets" / "models" / "raw"
OUT = Path(__file__).resolve().parent / "npc_skeletons.txt"


def read_glb(path: Path):
    data = path.read_bytes()
    magic, _, _ = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF", f"{path.name}: not a GLB"
    clen, _ = struct.unpack("<I4s", data[12:20])
    return json.loads(data[20:20 + clen]), len(data)


def summary(path: Path):
    gj, size = read_glb(path)
    tris = 0
    for m in gj.get("meshes", []):
        for p in m["primitives"]:
            acc = gj["accessors"][p["indices"] if "indices" in p else p["attributes"]["POSITION"]]
            tris += acc["count"] // 3
    imgs = []
    for im in gj.get("images", []):
        bv = gj["bufferViews"][im["bufferView"]] if "bufferView" in im else None
        imgs.append(f"{im.get('mimeType', '?')} {bv['byteLength'] // 1024 if bv else '?'} Ko")
    nodes = gj.get("nodes", [])
    skins = []
    for s in gj.get("skins", []):
        skins.append([nodes[j].get("name", f"#{j}") for j in s["joints"]])
    # parent de chaque articulation (pour la hiérarchie)
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    hier = []
    if gj.get("skins"):
        for j in gj["skins"][0]["joints"]:
            p = parent.get(j)
            hier.append((nodes[j].get("name", f"#{j}"), nodes[p].get("name", f"#{p}") if p is not None else "-"))
    anims = []
    for a in gj.get("animations", []):
        paths = sorted({ch["target"]["path"] for ch in a["channels"]})
        mx = 0.0
        for s in a["samplers"]:
            acc = gj["accessors"][s["input"]]
            if "max" in acc:
                mx = max(mx, acc["max"][0])
        targets = {nodes[ch["target"]["node"]].get("name") for ch in a["channels"]}
        anims.append({"name": a.get("name", "?"), "channels": len(a["channels"]), "paths": paths,
                      "duration": round(mx, 3), "targets": len(targets),
                      "pos_targets": sorted({nodes[ch["target"]["node"]].get("name") for ch in a["channels"]
                                             if ch["target"]["path"] == "translation"})})
    return {"file": path.name, "size": size, "tris": tris, "images": imgs, "skins": skins, "hier": hier,
            "anims": anims, "meshes": len(gj.get("meshes", [])), "materials": len(gj.get("materials", []))}


def main():
    files = sorted(RAW.glob("npc*_rigged*.glb"))
    infos = [summary(f) for f in files]
    lines = []
    for inf in infos:
        lines.append(f"=== {inf['file']}  ({inf['size'] / 1e6:.2f} Mo)")
        lines.append(f"  triangles : {inf['tris']}   meshes : {inf['meshes']}   matériaux : {inf['materials']}")
        lines.append(f"  textures  : {', '.join(inf['images']) or 'aucune'}")
        lines.append(f"  skins     : {len(inf['skins'])}  ({', '.join(str(len(s)) for s in inf['skins'])} articulations)")
        for a in inf["anims"]:
            lines.append(f"  animation : {a['name']!r}  {a['duration']} s, {a['channels']} canaux {a['paths']}, "
                         f"translation sur {a['pos_targets']}")
        if not inf["anims"]:
            lines.append("  animation : aucune")
        lines.append("  articulations (nom <- parent) :")
        for name, par in inf["hier"]:
            lines.append(f"    {name:<28} <- {par}")
        lines.append("")

    # comparaison
    ref = infos[0]
    ref_joints = ref["skins"][0] if ref["skins"] else []
    lines.append("=== COMPARAISON (référence : %s, %d articulations)" % (ref["file"], len(ref_joints)))
    all_same = True
    for inf in infos[1:]:
        j = inf["skins"][0] if inf["skins"] else []
        same_names = j == ref_joints
        same_set = set(j) == set(ref_joints)
        same_hier = inf["hier"] == ref["hier"]
        all_same &= same_names and same_hier
        verdict = "IDENTIQUE (noms, ordre, hiérarchie)" if same_names and same_hier else \
            ("mêmes noms, ordre/hiérarchie différents" if same_set else "DIFFÉRENT")
        lines.append(f"  {inf['file']:<24} {verdict}")
        if not same_set:
            lines.append(f"    manquants : {sorted(set(ref_joints) - set(j))}")
            lines.append(f"    en plus   : {sorted(set(j) - set(ref_joints))}")
    lines.append("")
    lines.append("=> " + ("Les six squelettes sont identiques : le clip de marche de npc01 peut être joué tel quel "
                          "sur chaque modèle (AnimationMixer par instance, §3.1)." if all_same else
                          "Squelettes différents : il faut une table de correspondance + SkeletonUtils.retargetClip (§3.1)."))
    text = "\n".join(lines)
    OUT.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
