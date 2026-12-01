const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

test('the Horn is a one-level Upgrade sold at the Garage', () => {
  assert.strictEqual(Rules.UPGRADES.horn.levels.length, 1);
  const s = { bank: 1000, stars: 0, upgrades: {}, best: 0 };
  assert.strictEqual(Rules.buyUpgrade(s, 'horn', 1000).save.upgrades.horn, 1);
});

test('the Horn only sounds once bought and off cooldown', () => {
  assert.strictEqual(Rules.hornReady(0, 0), false);
  assert.strictEqual(Rules.hornReady(1, 0), true);
  assert.strictEqual(Rules.hornReady(1, 3), false);
});

test('the Horn cooldown is 15 s', () => {
  assert.strictEqual(Rules.HORN_COOLDOWN, 15);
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

test('a honked car is pulled over to the curb in about 0.5 s, not a slow drift', () => {
  let side = 0;
  for (let t = 0; t < 0.3; t += 1 / 60) side = Rules.yieldSide(side, true, 1 / 60);
  assert.ok(side > 0.9, side);
  side = Rules.yieldSide(0, true, 0.5);   // one long frame: same result, never past the curb
  assert.ok(side > 0.9 && side <= 1, side);
});

test('a car back in traffic returns to the middle of its lane', () => {
  let side = 1;
  for (let t = 0; t < 1; t += 1 / 60) side = Rules.yieldSide(side, false, 1 / 60);
  assert.ok(side < 0.05, side);
});
