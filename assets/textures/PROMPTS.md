# Textures — prompts et réglages de génération

Généré avec Higgsfield le 30/11/2026 (avant intégration au jeu) : modèle `gpt_image_2_6`, `quality: high`, `resolution: 1k`,
`output_format: png`. Sorties brutes dans `raw/` (liste complète, URL et `job_id` : `textures_manifest.json`).
Aucune photo de référence d'Aït Baha n'a été fournie : le style est « Anti-Atlas occidental », pas spécifique à la ville.

Variantes retenues par l'utilisateur : toutes `_a` (#7, #8, #9, #10, #12 avaient aussi une variante `_b`, conservée dans `raw/`).

## Règles ajoutées à chaque prompt (TEXTURES_AITBAHA.md §3.2)

```
orthographic straight-on front view, perfectly flat, no perspective, no vanishing lines,
even diffuse overcast lighting, no cast shadows, no sun highlights,
no people, no cars, no vegetation in front, no sky, no ground,
no text, no letters, no logos, no signage text,
photographic texture for a 3D game, high detail, natural wear
```

Textures raccordables : `seamless tileable texture, edges wrap perfectly on all sides, uniform density, no central focal point`.
Modules horizontaux : `left and right edges match perfectly so the strip tiles horizontally, the wall continues to the very top and bottom edge`.

## Prompts (TEXTURES_AITBAHA.md §3.3)

| # | Fichier | Ratio | Prompt |
| --- | --- | --- | --- |
| 1 | wall_render_ochre | 1:1 | Close-up of a cement-rendered wall painted in faded pinkish ochre (#C99A7A), typical of houses in Aït Baha in the western Anti-Atlas, Morocco. Slightly uneven hand-applied render, sun-bleached paint, fine dust, a few hairline cracks and small patched areas. |
| 2 | wall_render_sand | 1:1 | Same as #1 but sandy beige paint (#D9C3A0), drier and more dusty, a few lighter repaint patches. |
| 3 | wall_render_terracotta | 1:1 | Same as #1 but pale terracotta paint (#B9775A), weathered, slightly chalky. |
| 4 | wall_stone | 1:1 | Traditional dry-stone masonry wall of the Anti-Atlas, Morocco: flat irregular stones laid in horizontal courses, grey-brown and ochre schist and sandstone (#8A7B6A), thin earth mortar joints, dusty. |
| 5 | wall_pise | 1:1 | Rammed-earth (pisé) wall from southern Morocco: ochre-brown compacted earth with visible horizontal formwork layers about 60 cm high, small stones and straw in the mix, eroded surface, small formwork holes in rows. |
| 6 | facade_res_ground | 16:9 | Ground floor of a modest house front in Aït Baha, Morocco, 6.4 m wide, one storey high: pinkish ochre render wall (#C99A7A), one painted green metal door (#2F6B4F) with simple geometric riveted panels on the left third, one small window with a dark wrought-iron grille on the right third, a darker dust band along the bottom 30 cm. |
| 7 | facade_res_upper | 16:9 | Upper floor of the same house front, 6.4 m wide, one storey high: pinkish ochre render wall, two small rectangular windows evenly spaced, each with a dark wrought-iron geometric grille and a thin painted frame, wooden shutters half open on one of them. |
| 8 | facade_shop_ground | 16:9 | Ground floor of a small shop row on the main street of Aït Baha, Morocco, 6.4 m wide, one storey high: two closed corrugated metal rolling shutters, painted (one blue #2D5D8C, one faded green), separated by an ochre rendered pillar, a plain painted band above the shutters with no text, dusty pavement edge at the very bottom. |
| 9 | facade_unfinished_top | 21:9, `background: transparent` | Unfinished top floor typical of Moroccan small towns: bare grey concrete pillars every 3.2 m with steel rebar sticking out of the top, empty space between pillars rendered as fully transparent background, a concrete slab edge at the bottom. |
| 10 | trim_parapet | 21:9 | Roof parapet band of a flat-roofed house in southern Morocco, horizontal strip: rendered pinkish ochre parapet with a simple stepped crenellation pattern on top and a thin projecting cement cornice line at the bottom. |
| 11 | roof_concrete | 1:1 | Flat concrete roof surface seen from above, rough grey-beige cement with dust, patched repairs, faint water stains. |
| 12 | minaret_shaft | 9:16 | One face of a square Souss-style minaret, vertical strip: plain off-white render (#E8DFD0) shaft, near the top a decorative band of blind arches and geometric relief, small arched opening, simple stepped merlons at the very top. |

## Routes (ROAD_TEXTURES_AITBAHA.md)

Même modèle et mêmes réglages, sorties dans `raw/` (URL et `job_id` : section `roads` de `textures_manifest (2).json`).
Variantes retenues par l'utilisateur : **R1 b** (ligne centrale la plus droite), **R2 a**, **R3 a**.

| # | Fichier final | Utilisation |
| --- | --- | --- |
| R1 | road_main_strip | route régionale : asphalte, ligne centrale pointillée, lignes de rive, bords sableux |
| R2 | road_street_strip | rues : asphalte rapiécé sans marquage, sable sur les bords |
| R3 | track_dirt_strip | pistes : terre ocre compactée, deux ornières |
| R4 | asphalt_tile | patchs de carrefour revêtus |
| R5 | dirt_tile | patchs de carrefour en terre |
| R6 | sidewalk_tile | trottoirs du centre |

Post-traitement : bandes non recadrées (752×1344 est plus large que 1:2 ; recadrer la largeur couperait les bords de la
route) mais redimensionnées en 512×1024 ; éclairage aplati dans la longueur seulement ; asphalte ramené à un gris neutre
de luminance 0,46 (lignes blanches et bords sableux préservés) ; terre ramenée vers le sol du terrain (`#c9a97a`, +15 % de chroma) ;
trottoir sans fondu de raccord (un fondu ne peut pas aligner les joints).

## Taxi

- Image de référence : `gpt_image_2_6` (grand taxi du Souss : monospace blanc compact, bande latérale à damier noir et jaune, enseigne jaune sur le toit, sans logo).
- Modèle 3D : `sam_3_3d` (image vers 3D) → `assets/models/raw/taxi_sam3d.glb` (15 888 triangles, 1,6 Mo, utilisé tel quel).

## Post-traitement

`tools/textures/process.py` (recadrage, éclairage aplati sur les matières unies, couleur des enduits ramenée à la palette,
raccord seulement si nécessaire, WebP q88), puis `tools/models/optimize_taxi.py` (copie du taxi + `textures.js` / `taxi.js` en base64).
