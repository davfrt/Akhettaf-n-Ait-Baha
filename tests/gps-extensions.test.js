const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

const save = (bank, upgrades = {}) => ({ bank, stars: 0, upgrades, best: 0 });

test('Trafic cannot be bought before the GPS, even with enough money', () => {
  assert.strictEqual(Rules.buyUpgrade(save(1e6), 'traffic'), null);
  assert.strictEqual(Rules.buyUpgrade(save(1e6, { nav: 0 }), 'traffic'), null);
});

test('with the GPS, Trafic costs about 200 $ and shows the traffic on the minimap', () => {
  const cost = Rules.UPGRADES.traffic.levels[0].cost;
  assert.ok(cost >= 150 && cost <= 250);
  const s = Rules.buyUpgrade(save(cost, { nav: 1 }), 'traffic');
  assert.deepStrictEqual(s.upgrades, { nav: 1, traffic: 1 });
  assert.strictEqual(Rules.upgradeEffects({}).traffic, false);
  assert.strictEqual(Rules.upgradeEffects(s.upgrades).traffic, true);
});
