const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ≉ ${b}`);

test('TIERS: temps alloué et Fare de chaque Tier (#10)', () => {
  assert.deepEqual(Rules.TIERS, {
    green: { time: 1.4, fare: 1 },
    yellow: { time: 1.0, fare: 1.5 },
    red: { time: 0.75, fare: 2.5 },
    shiny: { time: 0.6, fare: 5 },
  });
});

test('tierOdds: en début de Run, shiny est rare (5 %) et les chances font 100 %', () => {
  const o = Rules.tierOdds(0);
  near(o.shiny, 0.05);
  near(o.green + o.yellow + o.red + o.shiny, 1);
});

test('tierOdds: red et shiny deviennent plus fréquents au fil du Run, puis plafonnent', () => {
  const start = Rules.tierOdds(0), mid = Rules.tierOdds(15), late = Rules.tierOdds(30);
  assert.ok(mid.red > start.red && late.red > mid.red);
  assert.ok(mid.shiny > start.shiny && late.shiny > mid.shiny);
  assert.ok(late.green < start.green);
  assert.deepEqual(Rules.tierOdds(100), late);
});

test('tierOdds: la Radio (Dispatch) multiplie la chance de shiny, au détriment du green', () => {
  const base = Rules.tierOdds(0), radio = Rules.tierOdds(0, 2);
  near(radio.shiny, 0.1);
  near(radio.green, base.green - 0.05);
  near(radio.red, base.red);
});

test('rollTier: le tirage r ∈ [0, 1) tombe dans shiny, red, yellow puis green', () => {
  const o = Rules.tierOdds(0);
  assert.equal(Rules.rollTier(0, 0), 'shiny');
  assert.equal(Rules.rollTier(o.shiny + 0.001, 0), 'red');
  assert.equal(Rules.rollTier(o.shiny + o.red + 0.001, 0), 'yellow');
  assert.equal(Rules.rollTier(0.999, 0), 'green');
});

test('rollTier: plus de shiny plus tard dans le Run et avec la Radio', () => {
  assert.equal(Rules.rollTier(0.07, 0), 'red');
  assert.equal(Rules.rollTier(0.07, 30), 'shiny');
  assert.equal(Rules.rollTier(0.07, 0, 2), 'shiny');
});
