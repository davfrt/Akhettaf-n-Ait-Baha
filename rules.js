// Règles du jeu pures (sans THREE ni DOM), testées sous Node : node --test tests/
// Script classique, pas un module ES : un import local casserait l'ouverture en file://
var Rules = {
  // Fare d'une course : 10 $ + 0,08 $ par mètre de rue + 1 $ par virage, × facteur d'argent du Tier
  fare(distance, turns, tierFactor = 1) { return Math.round((10 + distance * 0.08 + turns) * tierFactor); },
  // Tip : jusqu'à 50 % du Fare, proportionnel au remplissage de la barre à la dépose ; comfort > 1 : la barre se vide moins vite
  tip(fare, timeLeft, timeAllot, comfort = 1) {
    const full = Math.max(0, 1 - (1 - timeLeft / timeAllot) / comfort);
    return Math.round(fare * 0.5 * full);
  },
  // temps alloué à une course (s) : distance par les rues / 8 m/s + 2 s par virage, × Tier, × resserrement du Run
  rideTime(distance, turns, tierFactor = 1, tightening = 1) { return (distance / 8 + turns * 2) * tierFactor * tightening; },
  // resserrement du chrono au fil du Run : 1 pendant les 5 premières courses, puis −1 % par course terminée, plancher 0,7
  runTightening(rides) { return Math.max(0.7, 1 - Math.max(0, rides - 5) / 100); },
  // nœuds du plus court chemin, de la source à `end`, depuis le tableau `prev` de Dijkstra (-1 = source)
  routeNodes(prev, end) {
    const path = [end];
    while (prev[path[path.length - 1]] >= 0) path.push(prev[path[path.length - 1]]);
    return path.reverse();
  },
  // virages d'un trajet [[x,z], …] : changements de direction de plus de 45° (segments nuls ignorés)
  countTurns(pts) {
    let turns = 0, px = 0, pz = 0, pl = 0;
    for (let i = 1; i < pts.length; i++) {
      const dx = pts[i][0] - pts[i - 1][0], dz = pts[i][1] - pts[i - 1][1], l = Math.hypot(dx, dz);
      if (l < 1e-6) continue;
      if (pl && (px * dx + pz * dz) / (pl * l) < Math.SQRT1_2) turns++;   // cos 45°
      px = dx; pz = dz; pl = l;
    }
    return turns;
  },

  // taxi qui touche un piéton (vitesse en m/s, < 0 en marche arrière)
  pedHit(speed) {
    if (speed > 15 / 3.6) return 'gameOver';
    return Math.abs(speed) > 1.5 ? 'bump' : null;
  },

  // un piéton ne s'engage sur la chaussée que si le taxi (à dist m) peut s'arrêter avec 1,5 s de marge
  mayStartCrossing(dist, speed, brake) {
    const v = Math.abs(speed);
    return dist > v * v / (2 * brake) + v * 1.5;
  },

  // un piéton n'apparaît jamais à moins de 60 m du taxi ni sous les yeux du joueur
  spawnAllowed(dist, inView) { return dist >= 60 && !inView; },

  // sauvegarde entre les Runs : JSON brut (ou null) -> { bank, stars, upgrades: { id: niveau }, best }
  // legacyBest = ancienne clé du record, relue pour que les joueurs gardent leur meilleur score
  readSave(raw, legacyBest) {
    let s;
    try { s = JSON.parse(raw); } catch { s = null; }
    s = s && typeof s === 'object' ? s : {};
    const num = v => (Number.isFinite(v) && v > 0 ? v : 0);
    return {
      bank: num(s.bank),
      stars: num(s.stars),
      upgrades: s.upgrades && typeof s.upgrades === 'object' && !Array.isArray(s.upgrades) ? s.upgrades : {},
      best: Math.max(num(s.best), num(Number(legacyBest))),
    };
  },

  // fin de Run : le Score part dans la Bank et devient le best Score s'il le dépasse
  endRun(save, score) {
    return { ...save, bank: save.bank + score, best: Math.max(save.best, score) };
  },

  // barre de temps d'un client : ne file qu'une fois à bord (aller le chercher n'est pas chronométré)
  tickRideTime(timeLeft, dt, aboard) { return aboard ? Math.max(0, timeLeft - dt) : timeLeft; },

  // délai (s) avant le prochain Client en attente sur la carte : 2 à 8 attendent à la fois, r ∈ [0, 1] au hasard
  clientSpawnDelay(waiting, r = Math.random()) {
    if (waiting >= 8) return Infinity;
    if (waiting < 2) return 0;
    return 10 + r * (waiting < 4 ? 5 : 30);
  },
};
if (typeof module !== 'undefined') module.exports = Rules;
