import test from "node:test";
import assert from "assert";

/* minimal fake‑DOM harness */
function createEnv() {
    const ctx = {
        canvas: {}, beginPath() {
        }, moveTo() {
        }, lineTo() {
        }, closePath() {
        }, fill() {
        }, clearRect() {
        },
    };
    const canvas = {
        width: 0, height: 0, getContext() {
            ctx.canvas = this;
            return ctx;
        },
    };
    global.document = {
        getElementById(id) {
            if (id === "c") return canvas;
            return {};
        },
    };
    global.window = {
        innerWidth: 100, innerHeight: 100, addEventListener() {
        },
    };
    global.requestAnimationFrame = () => {
    };
}

function cleanupEnv() {
    delete global.document;
    delete global.window;
    delete global.requestAnimationFrame;
}

/* module should bootstrap without throwing when a DOM is present */
test("module loads in a browser‑like environment", async () => {
    createEnv();
    try {
        await import("../tetris.js?dom" + Math.random());
        assert.ok(true);
    } finally {
        cleanupEnv();
    }
});
