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
  // barre de temps d'un client : ne file qu'une fois à bord (aller le chercher n'est pas chronométré)
  tickRideTime(timeLeft, dt, aboard) { return aboard ? Math.max(0, timeLeft - dt) : timeLeft; },
};
if (typeof module !== 'undefined') module.exports = Rules;
