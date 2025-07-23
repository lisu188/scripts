import test from 'node:test';
import assert from 'assert';
import { matMul, rotateAll, genOrientations, RX } from '../tetris_util.js';
import * as game from '../tetris.js';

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

test('project at zero angles is simple translation', () => {
  game.setView(0, 0, 0, 0);
  const res = game.project(1, 2, 3);
  assert.deepStrictEqual(res, [game.CELL, -2 * game.CELL]);
});

test('shade darkens color', () => {
  assert.strictEqual(game.shade('#112233', 0.5), 'rgb(8,17,25)');
});
