const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

test('the Horn is free: without any Upgrade it has a 15 s cooldown and reaches cars at 25 m, pedestrians at 20 m', () => {
  const h = Rules.horn(Rules.readSave(null, null).upgrades.horn);
  assert.deepStrictEqual([h.cooldown, h.cars, h.peds, h.fou], [15, 25, 20, false]);
});

test('Klaxon fou (250 $): 4 s cooldown, cars at 40 m, pedestrians at 35 m', () => {
  assert.deepStrictEqual(Rules.UPGRADES.horn.levels, [{ name: 'Klaxon fou', cost: 250 }]);
  const s = { bank: 1000, stars: 0, upgrades: {}, best: 0 };
  const h = Rules.horn(Rules.buyUpgrade(s, 'horn', 1000).save.upgrades.horn);
  assert.deepStrictEqual([h.cooldown, h.cars, h.peds, h.fou], [4, 40, 35, true]);
});

test('a save that owned the old Klaxon Upgrade gets Klaxon fou', () => {
  const save = Rules.readSave('{"upgrades":{"horn":1}}', null);
  assert.strictEqual(Rules.horn(save.upgrades.horn).fou, true);
});

test('a corrupted horn level falls back to a sane Horn', () => {
  assert.strictEqual(Rules.horn('x').cooldown, 15);
  assert.strictEqual(Rules.horn(-3).cooldown, 15);
  assert.strictEqual(Rules.horn(9).cooldown, 4);
});

// cap 0 = le taxi regarde vers +z
test('the Horn reaches what is ahead within range', () => {
  assert.strictEqual(Rules.hornAhead(0, 20, 0, 25), true);
  assert.strictEqual(Rules.hornAhead(5, 20, 0, 25), true);
});

test('the Horn ignores what is behind, beside or out of range', () => {
  assert.strictEqual(Rules.hornAhead(0, -10, 0, 25), false);
  assert.strictEqual(Rules.hornAhead(10, 1, 0, 25), false);
  assert.strictEqual(Rules.hornAhead(0, 26, 0, 25), false);
});

test('"ahead" follows the taxi heading', () => {
  assert.strictEqual(Rules.hornAhead(20, 0, Math.PI / 2, 25), true);
  assert.strictEqual(Rules.hornAhead(0, 20, Math.PI / 2, 25), false);
});

const pullOver = (rate, secs) => {
  let side = 0;
  for (let t = 0; t < secs - 1e-9; t += 1 / 60) side = Rules.yieldSide(side, 1, 1 / 60, rate);
  return side;
};
test('with the free Horn a car pulls over slowly, in about 1.5 s', () => {
  const rate = Rules.horn(0).rate;
  assert.ok(pullOver(rate, 1) < 0.85, 'still moving after 1 s');
  assert.ok(pullOver(rate, 1.5) > 0.88, 'pulled over after 1.5 s');
});

test('with Klaxon fou a car pulls over fast, in about 0.4 s', () => {
  const rate = Rules.horn(1).rate;
  assert.ok(pullOver(rate, 0.4) > 0.88);
  const side = Rules.yieldSide(0, 1, 0.5, rate);   // one long frame: never past the target
  assert.ok(side > 0.9 && side <= 1, side);
});

test('a car back in traffic returns to the middle of its lane', () => {
  let side = 1;
  for (let t = 0; t < 3; t += 1 / 60) side = Rules.yieldSide(side, 0, 1 / 60, Rules.horn(0).rate);
  assert.ok(side < 0.05, side);
});

// Géométrie : décalage du centre de la voiture depuis l'axe de la route, positif = à droite de son sens de marche.
// Rues ouvertes aux voitures : 6 m (living_street, la plus étroite) à 10 m ; trottoir de 2 m max à partir de w/2 + 0,2 m.
// Voitures : demi-largeur 0,84 (citadine) à 0,93 m (fourgon) ; taxi : 0,85 m (boîtes), 1 m au plus (modèle GLB).
const CAR = [0.84, 0.93], TAXI = [0.85, 1], WIDTHS = [6, 7, 9, 10];

test('a car in traffic drives in the middle of its lane', () => {
  assert.strictEqual(Rules.laneOffset(6, 0, 0.9, 0.85), 1.5);
});

test('a pulled-over car is at least half on the sidewalk, but not past it', () => {
  for (const w of WIDTHS) for (const c of CAR) for (const t of TAXI) {
    const o = Rules.laneOffset(w, 1, c, t);
    assert.ok(o >= w / 2, `w ${w}: centre ${o} on the curb or beyond`);
    assert.ok(o + c <= w / 2 + 0.2 + 2, `w ${w}: outer edge ${o + c} still on the sidewalk`);
  }
});

test('a car pulled over ahead in the taxi lane leaves room for the taxi to drive straight past', () => {
  for (const w of WIDTHS) for (const c of CAR) for (const t of TAXI) {
    const inner = Rules.laneOffset(w, 1, c, t) - c, taxiRight = w / 4 + t;   // taxi au milieu de la même voie
    assert.ok(inner - taxiRight >= 0.2, `w ${w}, car ${c}, taxi ${t}: gap ${inner - taxiRight}`);
  }
});

test('an oncoming car pulled over leaves the taxi room, whether it drives in its lane or in the middle of the street', () => {
  for (const w of WIDTHS) for (const c of CAR) for (const t of TAXI) {
    const inner = -(Rules.laneOffset(w, 1, c, t) - c);   // vu du taxi : la voiture d'en face se range à gauche
    assert.ok(w / 4 - t - inner >= 0.2 && -t - inner >= 0.2, `w ${w}`);
  }
});

test('Klaxon fou can send a car to the other edge, away from a taxi passing on its curb side', () => {
  for (const w of WIDTHS) for (const c of CAR) for (const t of TAXI)
    assert.ok(Math.abs(Rules.laneOffset(w, -1, c, t) + Rules.laneOffset(w, 1, c, t)) < 1e-9);
  const half = Rules.laneOffset(6, -0.5, 0.9, 0.85);   // en route vers l'autre bord
  assert.ok(half < 1.5 && half > -Rules.laneOffset(6, 1, 0.9, 0.85));
});
