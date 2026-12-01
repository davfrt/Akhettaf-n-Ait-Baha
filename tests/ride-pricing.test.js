const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

test('rideTime: distance par les rues à 8 m/s + 2 s par virage, sans plafond', () => {
  assert.equal(Rules.rideTime(400, 3), 56);
  assert.equal(Rules.rideTime(1600, 0), 200);
});

test('rideTime: multiplié par le facteur de Tier et le resserrement du Run', () => {
  assert.ok(Math.abs(Rules.rideTime(400, 3, 0.75, 0.9) - 37.8) < 1e-9);
});

test('fare: 10 $ + 0,08 $ par mètre de rue + 1 $ par virage, arrondi', () => {
  assert.equal(Rules.fare(0, 0), 10);
  assert.equal(Rules.fare(500, 0), 50);
  assert.equal(Rules.fare(500, 3), 53);
  assert.equal(Rules.fare(106, 0), 18); // 18,48 -> 18
});

test('fare: multipliée par le facteur d\'argent du Tier', () => {
  assert.equal(Rules.fare(500, 2, 1.5), 78);
});

test('tip: jusqu\'à 50 % du Fare, proportionnel au remplissage de la barre de temps à la dépose', () => {
  assert.equal(Rules.tip(40, 30, 30), 20);
  assert.equal(Rules.tip(40, 15, 30), 10);
  assert.equal(Rules.tip(40, 0, 30), 0);
});

test('tip: le confort divise la part vidée de la barre (elle se vide moins vite)', () => {
  assert.equal(Rules.tip(40, 15, 30, 2), 15);
});

test('runTightening: rien pendant les 5 premières courses, puis −1 % par course, plancher 70 %', () => {
  assert.equal(Rules.runTightening(0), 1);
  assert.equal(Rules.runTightening(5), 1);
  assert.equal(Rules.runTightening(6), 0.99);
  assert.equal(Rules.runTightening(15), 0.9);
  assert.equal(Rules.runTightening(35), 0.7);
  assert.equal(Rules.runTightening(200), 0.7);
});
