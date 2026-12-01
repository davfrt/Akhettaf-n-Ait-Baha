const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

const save = bank => ({ bank, stars: 2, upgrades: { engine: 1 }, best: 50 });

test('depositing moves cash in hand to the Bank', () => {
  assert.deepStrictEqual(Rules.deposit(save(100), 80, 30), { save: save(130), cash: 50 });
});

test('a deposit is capped by the cash in hand, never negative, in whole dollars', () => {
  assert.deepStrictEqual(Rules.deposit(save(100), 80, 500), { save: save(180), cash: 0 });
  assert.deepStrictEqual(Rules.deposit(save(100), 80, -20), { save: save(100), cash: 80 });
  assert.deepStrictEqual(Rules.deposit(save(100), 80, 12.6), { save: save(113), cash: 67 });
});

test('withdrawing takes starting cash for the next Run out of the Bank, the rest stays', () => {
  assert.deepStrictEqual(Rules.withdraw(save(300), 120), { save: save(180), cash: 120 });
});

test('a withdrawal is capped by the Bank and never negative', () => {
  assert.deepStrictEqual(Rules.withdraw(save(300), 1000), { save: save(0), cash: 300 });
  assert.deepStrictEqual(Rules.withdraw(save(300), -5), { save: save(300), cash: 0 });
});
