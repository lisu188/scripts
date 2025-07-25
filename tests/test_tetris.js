/* test_tetris.js – full regression + corner‑case suite for the 6×6×12 3‑D Tetris engine */

import test from "node:test";
import assert from "assert";
import {CELL, project, runHeadless, shade} from "../tetris.js";

/* ───────── helpers ───────── */
function withStubbedRandom(sequence, fn) {
    const original = Math.random;
    let idx = 0;
    Math.random = () => sequence[idx++ % sequence.length];
    try {
        return fn();
    } finally {
        Math.random = original;
    }
}

/* ───────── constants & utility exports ───────── */
test("CELL is a positive scalar", () => {
    assert.strictEqual(typeof CELL, "number");
    assert.ok(CELL > 0);
});

test("shade() scales each channel", () => {
    assert.strictEqual(shade("#808080", 0.5), "rgb(64,64,64)");
});

/* ───────── projection sanity ───────── */
test("project() returns finite 2‑tuple", () => {
    const [sx, sy] = project(1, 2, 3);
    assert.ok(Number.isFinite(sx) && Number.isFinite(sy));
});

/* ───────── runHeadless: basic contract ───────── */
test("0 steps → score 0", () => {
    assert.strictEqual(runHeadless(0), 0);
});

test("score is non‑negative", () => {
    assert.ok(runHeadless(500) >= 0);
});

test("larger step budget never lowers score", () => {
    const s250 = runHeadless(250);
    const s1000 = runHeadless(1000);
    assert.ok(s1000 >= s250);
});

/* ───────── deterministic RNG reproducibility ───────── */
test("stubbed RNG yields repeatable score", () => {
    const seq = [0.12, 0.34, 0.56, 0.78];
    const a = withStubbedRandom(seq, () => runHeadless(800));
    const b = withStubbedRandom(seq, () => runHeadless(800));
    assert.strictEqual(a, b);
});

/* ───────── pathological RNG edge cases ───────── */
test("RNG always 0 (same piece) completes without error", () => {
    const score = withStubbedRandom([0], () => runHeadless(1500));
    assert.ok(Number.isFinite(score));
});

test("RNG always 0.999 (other extreme) completes", () => {
    const score = withStubbedRandom([0.999], () => runHeadless(1500));
    assert.ok(Number.isFinite(score));
});

/* ───────── long simulation stability ───────── */
test("10 000 steps do not throw and accumulate score", () => {
    const s = runHeadless(10000);
    assert.ok(typeof s === "number" && s > 0);
});
