// Règles du jeu pures (sans THREE ni DOM), testées sous Node : node --test tests/
// Script classique, pas un module ES : un import local casserait l'ouverture en file://
var Rules = {
  // prix d'une course : 10 $ + 0,08 $ par mètre à vol d'oiseau entre prise en charge et dépose
  fare(straight) { return Math.round(10 + straight * 0.08); },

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
};
if (typeof module !== 'undefined') module.exports = Rules;
