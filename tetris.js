// 3D Tetris with 3D-aware autoplayer rendered using a simple
// projection. Arrow keys rotate the board for a pseudo 3D view.
import {
  RX,
  RY,
  RZ,
  matMul,
  rotateAll,
  genOrientations,
} from "./tetris_util.js";

const W = 6,
  D = 6,
  H = 12,
  SPEED = 300;
export const CELL = 20;
const SHAPES = [
  [
    [0, 0, 0],
    [1, 0, 0],
    [2, 0, 0],
    [3, 0, 0],
  ],
  [
    [0, 0, 0],
    [1, 0, 0],
    [0, 0, 1],
    [1, 0, 1],
  ],
  [
    [0, 0, 0],
    [1, 0, 0],
    [2, 0, 0],
    [0, 1, 0],
  ],
  [
    [0, 0, 0],
    [1, 0, 0],
    [2, 0, 0],
    [1, 1, 0],
  ],
  [
    [0, 0, 0],
    [1, 0, 0],
    [1, 1, 0],
    [2, 1, 0],
  ],
  [
    [0, 0, 0],
    [0, 0, 1],
    [0, 1, 1],
    [0, 1, 2],
  ],
];

let grid = Array.from({ length: H }, () =>
  Array.from({ length: D }, () => Array(W).fill(0)),
);
let piece, px, py, pz, orientations, target;
let score = 0;
let ctx;
export let originX, originY;
export let yaw = -Math.PI / 4,
  pitch = Math.PI / 6;
let info;

if (typeof document !== "undefined") {
  info = document.getElementById("info");
  init();
  spawn();
  render();
  requestAnimationFrame(loop);
}

let last = 0;
function loop(t) {
  requestAnimationFrame(loop);
  if (t - last > SPEED) {
    last = t;
    if (!step()) {
      alert("Game Over! Score " + score);
      return;
    }
    render();
  }
}

function init() {
  const canvas = document.getElementById("c");
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  ctx = canvas.getContext("2d");
  originX = canvas.width / 2;
  originY = H * CELL + 50;
  window.addEventListener("resize", () => {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    originX = canvas.width / 2;
    originY = H * CELL + 50;
  });
  window.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") yaw -= Math.PI / 12;
    else if (e.key === "ArrowRight") yaw += Math.PI / 12;
    else if (e.key === "ArrowUp")
      pitch = Math.min(Math.PI / 2, pitch + Math.PI / 12);
    else if (e.key === "ArrowDown")
      pitch = Math.max(-Math.PI / 2, pitch - Math.PI / 12);
  });
}

function project(x, y, z) {
  const cy = Math.cos(yaw),
    sy = Math.sin(yaw);
  const cp = Math.cos(pitch),
    sp = Math.sin(pitch);
  const x1 = cy * x - sy * z;
  const z1 = sy * x + cy * z;
  const y1 = cp * y - sp * z1;
  const sx = x1 * CELL;
  const sy2 = -y1 * CELL;
  return [sx + originX, sy2 + originY];
}

function shade(color, f) {
  const r = (parseInt(color.slice(1, 3), 16) * f) | 0;
  const g = (parseInt(color.slice(3, 5), 16) * f) | 0;
  const b = (parseInt(color.slice(5, 7), 16) * f) | 0;
  return `rgb(${r},${g},${b})`;
}

export function setView(y, p, ox = originX, oy = originY) {
  yaw = y;
  pitch = p;
  originX = ox;
  originY = oy;
}

function drawFace(points, color) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(points[0][0], points[0][1]);
  for (let i = 1; i < points.length; i++)
    ctx.lineTo(points[i][0], points[i][1]);
  ctx.closePath();
  ctx.fill();
}

function drawCube(x, y, z, color) {
  const p1 = project(x, y, z);
  const p2 = project(x + 1, y, z);
  const p3 = project(x + 1, y, z + 1);
  const p4 = project(x, y, z + 1);
  const p5 = project(x, y + 1, z);
  const p6 = project(x + 1, y + 1, z);
  const p7 = project(x + 1, y + 1, z + 1);
  const p8 = project(x, y + 1, z + 1);

  drawFace([p5, p6, p7, p8], shade(color, 1));
  drawFace([p5, p8, p4, p1], shade(color, 0.8));
  drawFace([p6, p7, p3, p2], shade(color, 0.6));
}

let rngFunc = Math.random;

function spawn(rng = rngFunc) {
  piece = SHAPES[(rng() * SHAPES.length) | 0].map((r) => r.slice());
  orientations = genOrientations(piece);
  px = Math.floor((W - Math.max(...piece.map((c) => c[0])) - 1) / 2);
  const maxY = Math.max(...piece.map((c) => c[1]));
  py = H - 1 - maxY;
  pz = Math.floor((D - Math.max(...piece.map((c) => c[2])) - 1) / 2);
  computeTarget();
}

function computeTarget() {
  let best = { score: Infinity, ori: orientations[0], x: px, z: pz, y: py };
  for (const ori of orientations) {
    const maxX = W - Math.max(...ori.map((c) => c[0])) - 1;
    const maxZ = D - Math.max(...ori.map((c) => c[2])) - 1;
    for (let x = 0; x <= maxX; x++) {
      for (let z = 0; z <= maxZ; z++) {
        let y = H - 1;
        while (y >= 0 && canPlace(ori, x, y, z)) y--;
        y++;
        if (y < 0 || !canPlace(ori, x, y, z)) continue;
        let sim = grid.map((layer) => layer.map((row) => row.slice()));
        for (const c of ori) sim[y + c[1]][z + c[2]][x + c[0]] = 1;
        let cleared = 0;
        sim = sim.filter((layer) => {
          if (layer.every((row) => row.every((v) => v))) {
            cleared++;
            return false;
          }
          return true;
        });
        while (sim.length < H)
          sim.push(Array.from({ length: D }, () => Array(W).fill(0)));
        let holes = 0,
          heights = [];
        for (let xi = 0; xi < W; xi++) {
          for (let zi = 0; zi < D; zi++) {
            let filled = false,
              h = 0;
            for (let yi = 0; yi < H; yi++) {
              if (sim[yi][zi][xi]) {
                filled = true;
                h = H - yi;
              } else if (filled) {
                holes++;
              }
            }
            heights.push(h);
          }
        }
        const maxH = Math.max(...heights);
        let bump = 0,
          idx = 0;
        for (let xi = 0; xi < W; xi++) {
          for (let zi = 0; zi < D; zi++, idx++) {
            if (xi < W - 1) bump += Math.abs(heights[idx] - heights[idx + D]);
            if (zi < D - 1) bump += Math.abs(heights[idx] - heights[idx + 1]);
          }
        }
        const totalH = heights.reduce((a, b) => a + b, 0);
        const score = totalH + holes * 10 + bump * 2 + maxH * 40 - cleared * 50;
        if (score < best.score) {
          best = { score, ori, x, z, y };
        }
      }
    }
  }
  target = best;
}

function canPlace(ori, x, y, z) {
  return ori.every((c) => {
    const X = x + c[0],
      Y = y + c[1],
      Z = z + c[2];
    return (
      X >= 0 && X < W && Z >= 0 && Z < D && Y >= 0 && Y < H && !grid[Y][Z][X]
    );
  });
}

function place(ori, x, y, z) {
  for (const c of ori) grid[y + c[1]][z + c[2]][x + c[0]] = 1;
}

function clearLayers() {
  let cleared = 0;
  grid = grid.filter((layer) => {
    if (layer.every((row) => row.every((v) => v))) {
      cleared++;
      return false;
    }
    return true;
  });
  while (grid.length < H)
    grid.push(Array.from({ length: D }, () => Array(W).fill(0)));
  score += cleared * 100;
  if (info) info.textContent = `Score: ${score}`;
}

function step() {
  if (piece !== target.ori) {
    piece = target.ori;
    orientations = genOrientations(piece);
    return true;
  }
  if (px < target.x) {
    px++;
    return true;
  }
  if (px > target.x) {
    px--;
    return true;
  }
  if (pz < target.z) {
    pz++;
    return true;
  }
  if (pz > target.z) {
    pz--;
    return true;
  }
  if (py > target.y) {
    py--;
    return true;
  }
  place(piece, px, py, pz);
  clearLayers();
  spawn();
  return canPlace(piece, px, py, pz);
}

function render() {
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  for (let y = 0; y < H; y++)
    for (let z = 0; z < D; z++)
      for (let x = 0; x < W; x++)
        if (grid[y][z][x]) drawCube(x, y, z, "#00aaaa");
  for (const c of target.ori)
    drawCube(
      target.x + c[0],
      target.y + c[1],
      target.z + c[2],
      "rgba(255,255,255,0.3)",
    );
  for (const c of piece) drawCube(px + c[0], py + c[1], pz + c[2], "#ffaa00");
}

function runHeadless(maxSteps = 10000, detailed = false, rng = Math.random) {
  grid = Array.from({ length: H }, () =>
    Array.from({ length: D }, () => Array(W).fill(0)),
  );
  score = 0;
  info = null;
  rngFunc = rng;
  spawn();
  let steps = 0;
  while (steps < maxSteps && step()) steps++;
  if (!detailed) return score;
  const heights = [];
  for (let xi = 0; xi < W; xi++) {
    for (let zi = 0; zi < D; zi++) {
      let h = 0;
      for (let yi = 0; yi < H; yi++) {
        if (grid[yi][zi][xi]) {
          h = H - yi;
          break;
        }
      }
      heights.push(h);
    }
  }
  return { score, steps, heights };
}

export { project, shade, runHeadless };
