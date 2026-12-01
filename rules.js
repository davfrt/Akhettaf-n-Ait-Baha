// Règles du jeu pures (sans THREE ni DOM), testées sous Node : node --test tests/
// Script classique, pas un module ES : un import local casserait l'ouverture en file://
var Rules = {
  // prix d'une course : 10 $ + 0,08 $ par mètre à vol d'oiseau entre prise en charge et dépose
  fare(straight) { return Math.round(10 + straight * 0.08); },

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
};
if (typeof module !== 'undefined') module.exports = Rules;
