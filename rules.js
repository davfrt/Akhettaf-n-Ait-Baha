// Règles du jeu pures (sans THREE ni DOM), testées sous Node : node --test tests/
// Script classique, pas un module ES : un import local casserait l'ouverture en file://
var Rules = {
  // prix d'une course : 10 $ + 0,08 $ par mètre à vol d'oiseau entre prise en charge et dépose
  fare(straight) { return Math.round(10 + straight * 0.08); },
  // barre de temps d'un client : ne file qu'une fois à bord (aller le chercher n'est pas chronométré)
  tickRideTime(timeLeft, dt, aboard) { return aboard ? Math.max(0, timeLeft - dt) : timeLeft; },
};
if (typeof module !== 'undefined') module.exports = Rules;
