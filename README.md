# Taxi-n-Ait-Baha

Jeu d'arcade 3D low-poly jouable dans le navigateur : conduis ton taxi dans une petite ville, récupère des clients et dépose-les à temps pour gagner un maximum d'argent.

## Jouer

Ouvre `index.html` dans un navigateur récent (connexion internet requise pour charger Three.js depuis le CDN).
Si la page reste blanche, lance un serveur local :

```bash
python -m http.server 8000
# puis http://localhost:8000
```

## Règles

- Arrête-toi dans la **zone verte** pour faire monter le client, puis dans la **zone jaune** pour le déposer.
- Chaque course dure **60 s maximum** : arrive trop tard et la partie est perdue.
- **Touche un immeuble** et la partie est perdue.
- Tarif : 10 $ + 0,12 $ par mètre ; pourboire de +50 % si tu arrives vite.
- Les courses deviennent plus longues et le chrono plus serré au fil de la partie.

## Contrôles

| Touche | Action |
| --- | --- |
| Z / W ou ↑ | Accélérer |
| S ou ↓ | Freiner, puis marche arrière |
| Q / A, D ou ← → | Tourner |
| Espace | Frein à main |
| Échap | Pause |

## Technique

Un seul fichier `index.html`, Three.js en module ES via CDN, aucun build. Ville générée par code (graine fixe), physique arcade maison, collisions rectangle orienté contre immeubles.
