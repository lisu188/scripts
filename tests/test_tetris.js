import test from "node:test";
import assert from "assert";
import { matMul, rotateAll, genOrientations, RX } from "../tetris_util.js";
import { project, shade, setView, CELL, runHeadless } from "../tetris.js";

test("matMul rotates point", () => {
  const p = [0, 1, 0];
  const res = matMul(RX, p);
  assert.deepStrictEqual(res, [0, 0, 1]);
});

test("rotateAll applies matrix to all points", () => {
  const shape = [
    [1, 0, 0],
    [0, 1, 0],
  ];
  const rotated = rotateAll(shape, RX);
  assert.deepStrictEqual(rotated, [matMul(RX, shape[0]), matMul(RX, shape[1])]);
});

test("genOrientations returns unique sets", () => {
  const shape = [
    [0, 0, 0],
    [1, 0, 0],
  ];
  const oris = genOrientations(shape);
  const keys = new Set(
    oris.map((o) =>
      o
        .map((c) => c.join(","))
        .sort()
        .join(";"),
    ),
  );
  assert.strictEqual(keys.size, oris.length);
  assert.ok(oris.length > 1);
});

test("project uses view parameters", () => {
  setView(0, 0, 0, 0);
  assert.deepStrictEqual(project(1, 0, 0), [CELL, 0]);
  setView(Math.PI / 2, 0, 0, 0);
  const p = project(1, 0, 0);
  assert.ok(Math.abs(p[0]) < 1e-9 && Math.abs(p[1]) < 1e-9);
});

test("shade scales color intensity", () => {
  assert.strictEqual(shade("#808080", 0.5), "rgb(64,64,64)");
});

test("runHeadless plays a full game", () => {
  const score = runHeadless();
  assert.strictEqual(typeof score, "number");
  assert.ok(score >= 0);
});

test("runHeadless executes requested steps", () => {
  const res = runHeadless(20, true);
  assert.strictEqual(res.steps, 20);
});

function rngFactory(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x80000000;
  };
}

test("autoplayer tries to fill the floor", () => {
  const rng = rngFactory(1);
  const res = runHeadless(100, true, rng);
  const filled = res.heights.filter((h) => h > 0).length;
  assert.ok(filled >= 10);
});
