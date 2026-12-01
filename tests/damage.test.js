const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

test('impactDamage: ~5 % à 10 km/h, 25 % à 40, 50 % à 60, rien en frôlant lentement', () => {
  assert.equal(Rules.impactDamage(10), 5);
  assert.equal(Rules.impactDamage(40), 25);
  assert.equal(Rules.impactDamage(60), 50);
  assert.equal(Rules.impactDamage(3), 0);
  assert.equal(Rules.impactDamage(25), 15);   // entre deux repères : interpolation linéaire
  assert.equal(Rules.impactDamage(80), 75);   // au-delà de 60 : même pente (1,25 %/km/h)
});

test("impactSide: côté du taxi touché, d'après la direction centre → point d'impact", () => {
  // taxi 2 m × 4 m (hw 1, hl 2), cap 0 = avant vers +z
  assert.equal(Rules.impactSide(0, 2, 0, 1, 2), 'front');
  assert.equal(Rules.impactSide(0, -2, 0, 1, 2), 'rear');
  assert.equal(Rules.impactSide(1, 0, 0, 1, 2), 'side');
  assert.equal(Rules.impactSide(-1, 0.5, 0, 1, 2), 'side');
  assert.equal(Rules.impactSide(1, 2, 0, 1, 2), 'front');   // coin avant : compte comme l'avant
  // cap π/2 = avant vers +x
  assert.equal(Rules.impactSide(2, 0, Math.PI / 2, 1, 2), 'front');
  assert.equal(Rules.impactSide(0, 1, Math.PI / 2, 1, 2), 'side');
});

const fresh = () => ({ engine: 0, steering: 0, brakes: 0, body: 0 });

test('hit: avant → Engine + Body, côté → Steering + Body, arrière → Brakes + Body', () => {
  assert.deepEqual(Rules.hit(fresh(), 'front', 40), { engine: 25, steering: 0, brakes: 0, body: 25 });
  assert.deepEqual(Rules.hit(fresh(), 'side', 10), { engine: 0, steering: 5, brakes: 0, body: 5 });
  assert.deepEqual(Rules.hit(fresh(), 'rear', 60), { engine: 0, steering: 0, brakes: 50, body: 50 });
});

test("hit: les Damage s'additionnent, plafonnés à 100 %, sans modifier l'état reçu", () => {
  const d = { engine: 90, steering: 0, brakes: 0, body: 40 };
  assert.deepEqual(Rules.hit(d, 'front', 40), { engine: 100, steering: 0, brakes: 0, body: 65 });
  assert.equal(d.engine, 90);
});

test('wrecked: fin du Run dès qu\'une Part atteint 100 %', () => {
  assert.equal(Rules.wrecked({ engine: 99, steering: 99, brakes: 99, body: 99 }), false);
  assert.equal(Rules.wrecked({ engine: 0, steering: 0, brakes: 100, body: 30 }), true);
});

test('damageColor: vert sous 40 %, jaune sous 75 %, rouge au-dessus', () => {
  assert.equal(Rules.damageColor(0), 'green');
  assert.equal(Rules.damageColor(39.9), 'green');
  assert.equal(Rules.damageColor(40), 'yellow');
  assert.equal(Rules.damageColor(74.9), 'yellow');
  assert.equal(Rules.damageColor(75), 'red');
});

test('damageFactor: une Part neuve ne pénalise pas, à 100 % elle divise son effet par deux', () => {
  assert.equal(Rules.damageFactor(0), 1);
  assert.equal(Rules.damageFactor(50), 0.75);
  assert.equal(Rules.damageFactor(100), 0.5);
});

test('crashTimeLoss: un choc retire Damage % ÷ 5 s à la barre de chaque Client à bord (#26)', () => {
  assert.equal(Rules.crashTimeLoss(Rules.impactDamage(10)), 1);
  assert.equal(Rules.crashTimeLoss(Rules.impactDamage(40)), 5);
  assert.equal(Rules.crashTimeLoss(Rules.impactDamage(60)), 10);
  assert.equal(Rules.crashTimeLoss(0), 0);
});
