// Règles du jeu pures (sans THREE ni DOM), testées sous Node : node --test tests/
// Script classique, pas un module ES : un import local casserait l'ouverture en file://
var Rules = {
  // prix d'une course : 10 $ + 0,08 $ par mètre à vol d'oiseau entre prise en charge et dépose
  fare(straight) { return Math.round(10 + straight * 0.08); },

  // Damage (%) infligés à chaque Part touchée selon la vitesse d'impact (km/h), interpolée entre repères
  // (rien sous 5 km/h : frôler un mur au pas ne casse rien) ; au-delà du dernier repère, même pente
  impactDamage(kmh) {
    const P = [[5, 0], [10, 5], [40, 25], [60, 50]];
    if (kmh <= P[0][0]) return 0;
    let i = 1;
    while (i < P.length - 1 && kmh > P[i][0]) i++;
    const [x0, y0] = P[i - 1], [x1, y1] = P[i];
    return y0 + (kmh - x0) * (y1 - y0) / (x1 - x0);
  },

  // côté du taxi touché : 'front' | 'rear' | 'side'. (dx, dz) va du centre du taxi vers le point d'impact
  // (ou dans la direction du choc) ; avant du taxi = (sin cap, cos cap) ; hw/hl = demi-largeur/longueur.
  // Le rayon sort par l'avant/l'arrière si |avant|/hl >= |côté|/hw (les coins comptent pour l'avant/l'arrière)
  impactSide(dx, dz, heading, hw, hl) {
    const fwd = dx * Math.sin(heading) + dz * Math.cos(heading);
    const lat = dx * Math.cos(heading) - dz * Math.sin(heading);
    if (Math.abs(fwd) / hl >= Math.abs(lat) / hw) return fwd > 0 ? 'front' : 'rear';
    return 'side';
  },

  // Parts touchées par un choc selon le côté ; la carrosserie (Body) prend tous les coups
  HIT_PARTS: { front: ['engine', 'body'], side: ['steering', 'body'], rear: ['brakes', 'body'] },

  // nouvel état des Damage (% par Part, plafonné à 100) après un choc de ce côté à cette vitesse (km/h)
  hit(damage, side, kmh) {
    const d = { ...damage }, amount = Rules.impactDamage(kmh);
    for (const p of Rules.HIT_PARTS[side]) d[p] = Math.min(100, d[p] + amount);
    return d;
  },

  // le Run s'arrête dès qu'une Part est à 100 %
  wrecked(damage) { return Object.values(damage).some(v => v >= 100); },

  // couleur d'une Part sur le HUD
  damageColor(pct) { return pct < 40 ? 'green' : pct < 75 ? 'yellow' : 'red'; },

  // multiplicateur de l'effet d'une Part abîmée (Engine : vitesse max, Steering : braquage, Brakes : freinage)
  damageFactor(pct) { return 1 - pct / 200; },
};
if (typeof module !== 'undefined') module.exports = Rules;
