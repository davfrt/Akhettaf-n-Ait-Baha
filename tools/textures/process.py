#!/usr/bin/env python3
"""Post-traitement des textures Higgsfield (TEXTURES_AITBAHA.md §4).

Entrée : assets/textures/raw/*.png (sorties Higgsfield, jamais modifiées)
Sortie : assets/textures/*.webp + tools/textures/tile_preview_<nom>.png

    python tools/textures/process.py

Déterministe : mêmes entrées -> mêmes fichiers.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "assets" / "textures" / "raw"
OUT = ROOT / "assets" / "textures"
PREV = ROOT / "tools" / "textures"

# variantes choisies par l'utilisateur (30/11/2026) : toutes « a »
# kind: "both" = raccord sur les 2 axes, "x" = raccord horizontal seulement
TEXTURES = [
    # nom,                    variante, kind,  taille finale, recadrage,          couleur cible
    ("wall_render_ochre",      "a", "both", (1024, 1024), None,                "#C99A7A"),
    ("wall_render_sand",       "a", "both", (1024, 1024), None,                "#D9C3A0"),
    ("wall_render_terracotta", "a", "both", (1024, 1024), None,                "#B9775A"),
    ("wall_stone",             "a", "both", (1024, 1024), None,                None),
    ("wall_pise",              "a", "both", (1024, 1024), None,                None),
    # 16:9 -> 2:1 en gardant toute la largeur ; rez-de-chaussée : on coupe en haut pour ne pas couper la porte
    ("facade_res_ground",      "a", "x",    (1024, 512),  ("ratio", 2.0, "bottom"), None),
    ("facade_res_upper",       "a", "x",    (1024, 512),  ("ratio", 2.0, "center"), None),
    ("facade_shop_ground",     "a", "x",    (1024, 512),  ("ratio", 2.0, "center"), None),
    # bandes : on garde tout le motif (pas de recadrage), l'étirement vertical est compensé par les UV en jeu
    ("facade_unfinished_top",  "a", "x",    (1024, 256),  None,                None),
    ("trim_parapet",           "a", "x",    (1024, 128),  ("parapet",),        None),
    ("roof_concrete",          "a", "both", (512, 512),   None,                None),
    ("minaret_shaft",          "a", "x",    (512, 1024),  ("ratio", 0.5, "center"), None),
    # routes (ROAD_TEXTURES_AITBAHA.md) — variantes choisies : R1 b, R2 a, R3 a.
    # Bandes 752x1344 (plus larges que 1:2) : pas de recadrage, les bords gauche/droit SONT les bords de la route ;
    # on redimensionne en 512x1024 (étirement vertical de 12 %). Raccord vertical seulement ("y").
    ("road_main_strip",        "b", "y",    (512, 1024),  None,                "asphalt_lines"),
    ("road_street_strip",      "a", "y",    (512, 1024),  None,                "asphalt"),
    ("track_dirt_strip",       "a", "y",    (512, 1024),  None,                "dirt"),
    ("asphalt_tile",           "a", "both", (1024, 1024), None,                "asphalt"),
    ("dirt_tile",              "a", "both", (1024, 1024), None,                "dirt"),
    ("sidewalk_tile",          "a", "both", (1024, 1024), None,                None),
]
ARID = "#c9a97a"          # couleur du sol aride du terrain (OSM_MAP_INTEGRATION.md §7.2)
ASPHALT_LUM = 0.46        # luminance moyenne visée (sRGB) : gris délavé par le soleil, entre 0,42 et 0,50


# --------------------------------------------------------------------------- couleur
def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


M_RGB2XYZ = np.array([[0.4124564, 0.3575761, 0.1804375],
                      [0.2126729, 0.7151522, 0.0721750],
                      [0.0193339, 0.1191920, 0.9503041]])
WHITE = np.array([0.95047, 1.0, 1.08883])


def lin_to_lab(rgb):
    xyz = rgb @ M_RGB2XYZ.T / WHITE
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_to_lin(lab):
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    xyz = np.where(f > 6 / 29, f ** 3, 3 * (6 / 29) ** 2 * (f - 4 / 29)) * WHITE
    return xyz @ np.linalg.inv(M_RGB2XYZ).T


def hex_lin(h):
    return srgb_to_lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=float) / 255)


# --------------------------------------------------------------------------- étapes
def crop(im: Image.Image, spec) -> Image.Image:
    if spec is None or spec[0] != "ratio":
        return im
    _, ratio, anchor = spec
    w, h = im.size
    if w / h < ratio:                        # trop haute : on réduit la hauteur
        nh = round(w / ratio)
        top = {"center": (h - nh) // 2, "bottom": h - nh, "top": 0}[anchor]
        return im.crop((0, top, w, top + nh))
    nw = round(h * ratio)                    # trop large : on réduit la largeur (centré)
    left = (w - nw) // 2
    return im.crop((left, 0, left + nw, h))


def flatten_light(lin: np.ndarray) -> np.ndarray:
    """Divise par un flou gaussien large de la luminance, remultiplie par la moyenne (supprime les dégradés)."""
    lum = lin[..., :3] @ np.array([0.2126, 0.7152, 0.0722])
    sigma = max(lum.shape) / 6
    blur = ndimage.gaussian_filter(lum, sigma, mode="wrap")
    out = lin.copy()
    out[..., :3] = np.clip(lin[..., :3] / np.maximum(blur, 1e-4)[..., None] * lum.mean(), 0, 1)
    return out


def match_color(lin: np.ndarray, target_hex: str) -> np.ndarray:
    lab = lin_to_lab(lin[..., :3])
    tgt = lin_to_lab(hex_lin(target_hex)[None, None, :])[0, 0]
    lab = lab - lab.reshape(-1, 3).mean(0) + tgt    # même moyenne que la couleur cible, écart-type d'origine
    out = lin.copy()
    out[..., :3] = np.clip(lab_to_lin(lab), 0, 1)
    return out


def flatten_light_y(lin: np.ndarray) -> np.ndarray:
    """Bandes de route : on ne corrige que le dégradé dans la longueur (profil des lignes), jamais le profil en
    travers (asphalte sombre au centre, bords sableux clairs)."""
    lum = lin[..., :3] @ np.array([0.2126, 0.7152, 0.0722])
    rows = ndimage.gaussian_filter1d(lum.mean(1), lum.shape[0] / 6, mode="wrap")
    out = lin.copy()
    out[..., :3] = np.clip(lin[..., :3] / np.maximum(rows, 1e-4)[:, None, None] * lum.mean(), 0, 1)
    return out


def match_road(lin: np.ndarray, mode: str) -> np.ndarray:
    """dirt : moyenne ramenée vers le sol aride du terrain, +15 % de chroma pour rester lisible comme une piste.
    asphalt : teinte neutre et luminance moyenne ASPHALT_LUM ; asphalt_lines : idem mais lignes blanches intactes.
    Pour l'asphalte, la correction est pondérée par (1 - « sable ») : les bords sableux gardent leur couleur."""
    out = lin.copy()
    lab = lin_to_lab(lin[..., :3])
    if mode == "dirt":
        tgt = lin_to_lab(hex_lin(ARID)[None, None, :])[0, 0]
        tgt[1:] *= 1.15
        lab = lab - lab.reshape(-1, 3).mean(0) + tgt
        out[..., :3] = np.clip(lab_to_lin(lab), 0, 1)
        return out
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    srgb = lin_to_srgb(lin[..., :3])
    white = (srgb.mean(-1) > 0.72) & (chroma < 12) if mode == "asphalt_lines" else np.zeros(chroma.shape, bool)
    grey = (chroma < 14) & ~white                                   # pixels d'asphalte (référence de la correction)
    w = np.clip(1 - (chroma - 8) / 22, 0, 1) * ~white               # poids : 1 sur l'asphalte, 0 sur le sable / lignes
    shift_ab = -lab[grey][:, 1:].mean(0)                            # neutralise la dominante de couleur
    lab[..., 1:] += w[..., None] * shift_ab
    cur = (lin_to_srgb(lab_to_lin(lab)) @ np.array([0.2126, 0.7152, 0.0722]))[grey].mean()
    lab[..., 0] += w * (ASPHALT_LUM - cur) * 100                    # approx. : 1 point de L ≈ 0,01 de luminance sRGB
    out[..., :3] = np.clip(lab_to_lin(lab), 0, 1)
    return out


def feather(n: int, band: float) -> np.ndarray:
    """1 près des bords, 0 au centre, transition douce sur `band` (fraction de n)."""
    b = max(2, int(n * band))
    d = np.minimum(np.arange(n), np.arange(n)[::-1]).astype(float)
    return np.clip(1 - (d - b * 0.25) / (b * 0.75), 0, 1) ** 1.5


def seam_score(a: np.ndarray, axes) -> float:
    """Écart du raccord : différence bord gauche/droit (haut/bas) MOINS la différence moyenne entre deux colonnes
    (lignes) voisines à l'intérieur. Sur une matière granuleuse, deux colonnes voisines diffèrent déjà de ~10/255 :
    un raccord invisible a donc un excès ~0. Pixels transparents ignorés (prémultiplication par l'alpha)."""
    p = a[..., :3] * a[..., 3:4]
    s = []
    if "x" in axes:
        s.append(np.abs(p[:, 0] - p[:, -1]).mean() - np.abs(np.diff(p, axis=1)).mean())
    if "y" in axes:
        s.append(np.abs(p[0] - p[-1]).mean() - np.abs(np.diff(p, axis=0)).mean())
    return max(s)


AXES = {"both": "xy", "x": "x", "y": "y"}


def make_seamless(a: np.ndarray, kind: str, band: float = 0.12) -> np.ndarray:
    axes = AXES[kind]
    for _ in range(2):
        h, w = a.shape[:2]
        rolled, m = a, np.zeros((h, w))
        if "x" in axes:
            rolled = np.roll(rolled, w // 2, axis=1)
            m = np.maximum(m, feather(w, band)[None, :])
        if "y" in axes:                          # bandes de route : jamais de fondu sur les bords gauche/droit
            rolled = np.roll(rolled, h // 2, axis=0)
            m = np.maximum(m, feather(h, band)[:, None])
        a = a * (1 - m[..., None]) + rolled * m[..., None]
        if seam_score(a, axes) <= 4 / 255:
            break
    return a


def key_parapet(im: Image.Image) -> Image.Image:
    """Le parapet a été généré sur fond gris uni : on le rend transparent (flood-fill depuis le haut et le bas)
    puis on recadre sur la bande utile."""
    a = np.asarray(im.convert("RGB")).astype(float)
    bg = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), axis=0)
    close = np.abs(a - bg).max(-1) < 22
    lab, _ = ndimage.label(close)
    edge = set(np.unique(lab[0])) | set(np.unique(lab[-1]))
    edge.discard(0)
    bgmask = np.isin(lab, list(edge))
    rows = np.where((~bgmask).mean(1) > 0.02)[0]
    alpha = np.where(bgmask, 0, 255).astype(np.uint8)
    rgba = np.dstack([a.astype(np.uint8), alpha])[rows.min():rows.max() + 1]
    return Image.fromarray(rgba, "RGBA")


def tile_preview(img: Image.Image, kind: str, path: Path):
    nx, ny = {"both": (3, 3), "y": (1, 4)}.get(kind, (4, 1) if img.width >= img.height else (4, 2))
    t = img.convert("RGBA")
    if t.width > 512:
        t = t.resize((512, round(512 * t.height / t.width)), Image.LANCZOS)
    canvas = Image.new("RGBA", (t.width * nx, t.height * ny), (255, 0, 255, 255))
    for i in range(nx):
        for j in range(ny):
            canvas.alpha_composite(t, (i * t.width, j * t.height))
    canvas.convert("RGB").save(path, optimize=True)


# --------------------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, var, kind, size, crop_spec, target in TEXTURES:
        src = RAW / f"{name}_{var}.png"
        if not src.exists():
            print(f"missing {src}", file=sys.stderr)
            sys.exit(1)
        im = Image.open(src)
        im = key_parapet(im) if crop_spec and crop_spec[0] == "parapet" else crop(im, crop_spec)
        arr = np.asarray(im.convert("RGBA")).astype(float) / 255
        lin = arr.copy()
        lin[..., :3] = srgb_to_lin(arr[..., :3])
        if kind == "both":                      # éclairage aplati seulement sur les matières unies :
            lin = flatten_light(lin)            # sur une façade, la porte sombre fausserait le flou
        elif kind == "y":
            lin = flatten_light_y(lin)
        if target and target.startswith("#"):
            lin = match_color(lin, target)
        elif target:
            lin = match_road(lin, target)
        before = seam_score(lin, AXES[kind])
        # déjà raccord : le fondu ne ferait qu'ajouter des fantômes ; trottoir : un fondu ne peut pas aligner des joints
        if before > 4 / 255 and name not in ("sidewalk_tile",):
            lin = make_seamless(lin, kind)
        after = seam_score(lin, AXES[kind])
        out = lin.copy()
        out[..., :3] = lin_to_srgb(lin[..., :3])
        has_alpha = name in ("facade_unfinished_top", "trim_parapet")
        img = Image.fromarray(np.round(out * 255).astype(np.uint8), "RGBA").resize(size, Image.LANCZOS)
        if not has_alpha:
            img = img.convert("RGB")
        buf = io.BytesIO()
        img.save(buf, "WEBP", quality=88, method=6, exact=has_alpha)
        (OUT / f"{name}.webp").write_bytes(buf.getvalue())
        tile_preview(img, kind, PREV / f"tile_preview_{name}.png")
        total += len(buf.getvalue())
        print(f"{name:24s} {size[0]}x{size[1]} {'RGBA' if has_alpha else 'RGB '} {len(buf.getvalue()) / 1024:6.0f} KB  "
              f"seam {before * 255:5.1f} -> {after * 255:4.1f} /255")
    print(f"total {total / 1024 / 1024:.2f} MB (target < 6 MB)")


if __name__ == "__main__":
    main()
