import test from 'node:test';
import assert from 'assert';
import { matMul, rotateAll, genOrientations, RX } from '../tetris_util.js';

test('matMul rotates point', () => {
  const p = [0, 1, 0];
  const res = matMul(RX, p);
  assert.deepStrictEqual(res, [0, 0, 1]);
});

test('rotateAll applies matrix to all points', () => {
  const shape = [[1,0,0],[0,1,0]];
  const rotated = rotateAll(shape, RX);
  assert.deepStrictEqual(rotated, [matMul(RX, shape[0]), matMul(RX, shape[1])]);
});

test('genOrientations returns unique sets', () => {
  const shape = [[0,0,0],[1,0,0]];
  const oris = genOrientations(shape);
  const keys = new Set(oris.map(o => o.map(c => c.join(',')).sort().join(';')));
  assert.strictEqual(keys.size, oris.length);
  assert.ok(oris.length > 1);
});
