# Taxi-n-Ait-Baha

Jeu d'arcade 3D low-poly jouable dans le navigateur : conduis ton taxi dans les **vraies rues d'Aït Baha (Maroc)**, récupère des clients et dépose-les à temps pour gagner un maximum d'argent.

## Jouer

Double-clique sur `index.html` (connexion internet requise pour charger Three.js depuis le CDN).
La carte est fournie dans `city.js` / `city.json` : aucun appel à une API de données pendant le jeu.
Si la page reste blanche, lance un serveur local :

```bash
python -m http.server 8000
# puis http://localhost:8000
```

## Règles

- Arrête-toi dans la **zone verte** pour faire monter le client, puis dans la **zone jaune** pour le déposer.
- Environ une course sur deux mène à un **vrai lieu** d'Aït Baha : pharmacies, cafés, Hôtel Al Adarissa, Terminus, TOTAL…
- Chaque course dure **60 s maximum** (chrono calculé sur la distance réelle par les rues) : arrive trop tard et la partie est perdue.
- **Touche un bâtiment ou tombe dans l'oued** et la partie est perdue : traverse par le pont.
- Hors des routes, le taxi roule au ralenti ; en montée il ralentit, en descente il accélère.
- Le revêtement compte : vitesse max 100 % sur la route principale, 90 % dans les rues, 75 % sur les pistes (et moins d'adhérence en virage).
- Tarif : 10 $ + 0,08 $ par mètre ; pourboire de +50 % si tu arrives vite.

## Contrôles

| Touche | Action |
| --- | --- |
| Z / W ou ↑ | Accélérer |
| S ou ↓ | Freiner, puis marche arrière |
| Q / A, D ou ← → | Tourner |
| Espace | Frein à main |
| Échap | Pause |

## La carte

Zone de 1,4 km × 1,2 km (bbox S 30.06492, W -9.16189, N 30.07565, E -9.14734), générée par `tools/build_city.py` :

| Couche | Source | Réel ? |
| --- | --- | --- |
| Rues, pont, oued, sols, lieux | OpenStreetMap | Réel |
| Relief | Copernicus DEM GLO-30, lissé, grille 5 m | Réel (534–667 m) |
| Bâtiments | 6 bâtiments OSM + **1 839 générés** le long des rues | **Approximé** : aucune source libre d'empreintes satellite ne couvre Aït Baha |
| Hauteurs des bâtiments | Heuristique selon la surface (1 à 3 étages) | Approximé |
| Arbres | Semés dans les champs et le long de l'oued | Approximé |
| Façades, toits, minaret | 12 textures générées avec Higgsfield (style Anti-Atlas occidental) | Généré |
| Revêtements | Route principale (2,7 km), rues goudronnées (15,0 km), pistes (1,7 km), carrefours, trottoirs : 6 textures Higgsfield, classe déduite d'OSM (type, `surface`, position en ville) | Généré, classement approximé |
| Taxi | Grand taxi du Souss, modèle 3D généré avec Higgsfield (SAM 3D) | Généré |

Textures et taxi : voir [`assets/textures/PROMPTS.md`](assets/textures/PROMPTS.md). Pour les régénérer après une modification :
`python tools/textures/process.py` puis `python tools/models/optimize_taxi.py`.

Pour régénérer la carte ou l'adapter à une autre ville : voir [`tools/README.md`](tools/README.md).

## Technique

`index.html` unique, Three.js 0.160 en module ES via CDN, aucun build.
Routes en 6 meshes (route principale, rues, pistes, patchs de carrefour asphalte / terre, trottoirs), bords fondus dans le
terrain par le shader. Bâtiments : un seul mesh à 12 groupes
(un draw call par texture), murs construits arête par arête avec des UV en mètres (modules de 3,2 m, jamais de porte coupée),
physique arcade maison, collisions rectangle orienté contre polygones, plus court chemin (Dijkstra) pour le chrono des courses.
Qualité adaptative : ombres 1024 px et résolution 1x si le jeu passe sous 50 fps.

## Crédits

- © OpenStreetMap contributors (ODbL)
- Relief : produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved
- Bâtiments générés procéduralement le long des rues OSM
- Textures : générées avec Higgsfield
- Road textures: generated with Higgsfield
- Taxi model: generated with Higgsfield (SAM 3D)
