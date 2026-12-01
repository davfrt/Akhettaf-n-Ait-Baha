const test = require('node:test');
const assert = require('node:assert');
const Rules = require('../rules.js');

test('fare: 10 $ de base + 0,08 $ par mètre, arrondi', () => {
  assert.equal(Rules.fare(0), 10);
  assert.equal(Rules.fare(500), 50);
  assert.equal(Rules.fare(106), 18); // 18,48 -> 18
});
