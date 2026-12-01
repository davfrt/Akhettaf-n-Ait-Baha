const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

const dmg = { engine: 30, steering: 0, brakes: 12.4, body: 55 };

test('repairing a Part costs 1 $ per % and resets it to 0', () => {
  const r = Rules.repair(dmg, 'engine', 100);
  assert.deepStrictEqual(r, { damage: { ...dmg, engine: 0 }, money: 70 });
});

test('a fractional % is rounded up to the dollar', () => {
  assert.strictEqual(Rules.repair(dmg, 'brakes', 100).money, 87);
});

test('short of money, the Part is repaired as far as the money goes', () => {
  const r = Rules.repair(dmg, 'body', 20);
  assert.deepStrictEqual(r, { damage: { ...dmg, body: 35 }, money: 0 });
});

test('a cheaper price per % (Mechanic discount) repairs more for the same money', () => {
  const r = Rules.repair(dmg, 'engine', 12, 0.5);
  assert.deepStrictEqual(r, { damage: { ...dmg, engine: 6 }, money: 0 });
});

const save = (stars = 0, upgrades = {}) => ({ bank: 7, stars, upgrades, best: 0 });

test('buying an Upgrade takes its next level\'s cost from the cash in hand, not the Bank', () => {
  const cost = Rules.UPGRADES.engine.levels[0].cost;
  assert.deepStrictEqual(Rules.buyUpgrade(save(), 'engine', cost + 5), { save: save(0, { engine: 1 }), cash: 5 });
});

test('an Upgrade the cash in hand cannot pay for is not bought', () => {
  assert.strictEqual(Rules.buyUpgrade(save(), 'engine', Rules.UPGRADES.engine.levels[0].cost - 1), null);
});

test('a top level also needs (and spends) Stars from the save', () => {
  const top = Rules.UPGRADES.engine.levels[2];
  assert.ok(top.stars > 0);
  assert.strictEqual(Rules.buyUpgrade(save(top.stars - 1, { engine: 2 }), 'engine', top.cost), null);
  assert.deepStrictEqual(Rules.buyUpgrade(save(top.stars, { engine: 2 }), 'engine', top.cost), { save: save(0, { engine: 3 }), cash: 0 });
});

test('a maxed or unknown Upgrade cannot be bought', () => {
  assert.strictEqual(Rules.buyUpgrade(save(1e9, { engine: 3 }), 'engine', 1e9), null);
  assert.strictEqual(Rules.buyUpgrade(save(1e9), 'nope', 1e9), null);
});

test('buying keeps the other Upgrades', () => {
  const r = Rules.buyUpgrade(save(0, { engine: 1 }), 'nav', 1e6);
  assert.deepStrictEqual(r.save.upgrades, { engine: 1, nav: 1 });
});
