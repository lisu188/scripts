// 3D Tetris with 3D-aware autoplayer rendered using a simple
// isometric projection so it works without external libraries.
import { RX, RY, RZ, matMul, rotateAll, genOrientations } from './tetris_util.js';

const W = 6, D = 6, H = 12, CELL = 20, SPEED = 300;
const SHAPES = [
  [[0,0,0],[1,0,0],[2,0,0],[3,0,0]],
  [[0,0,0],[1,0,0],[0,0,1],[1,0,1]],
  [[0,0,0],[1,0,0],[2,0,0],[0,1,0]],
  [[0,0,0],[1,0,0],[2,0,0],[1,1,0]],
  [[0,0,0],[1,0,0],[1,1,0],[2,1,0]],
  [[0,0,0],[0,0,1],[0,1,1],[0,1,2]]
];

let grid = Array.from({length:H}, () =>
  Array.from({length:D}, () => Array(W).fill(0))
);
let piece, px, py, pz, orientations, target;
let score = 0;
let ctx, originX, originY;
const info = document.getElementById('info');

init();
spawn();
render();

let last = 0;
function loop(t) {
  requestAnimationFrame(loop);
  if (t - last > SPEED) {
    last = t;
    if (!step()) {
      alert('Game Over! Score ' + score);
      return;
    }
    render();
  }
}
requestAnimationFrame(loop);

function init() {
  const canvas = document.getElementById('c');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  ctx = canvas.getContext('2d');
  originX = canvas.width / 2;
  originY = H * CELL + 50;
  window.addEventListener('resize', () => {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    originX = canvas.width / 2;
    originY = H * CELL + 50;
  });
}

function iso(x, y, z) {
  const angle = Math.PI / 6;
  const sx = (x - z) * Math.cos(angle) * CELL;
  const sy = (x + z) * Math.sin(angle) * CELL - y * CELL;
  return [sx + originX, sy + originY];
}

function drawCube(x, y, z, color) {
  const [sx, sy] = iso(x, y, z);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(sx, sy);
  ctx.lineTo(sx + CELL, sy - CELL / 2);
  ctx.lineTo(sx, sy - CELL);
  ctx.lineTo(sx - CELL, sy - CELL / 2);
  ctx.closePath();
  ctx.fill();
}

function spawn() {
  piece = SHAPES[Math.random() * SHAPES.length | 0].map(r => r.slice());
  orientations = genOrientations(piece);
  px = Math.floor((W - Math.max(...piece.map(c => c[0])) - 1) / 2);
  py = H - 1;
  pz = Math.floor((D - Math.max(...piece.map(c => c[2])) - 1) / 2);
  computeTarget();
}

function computeTarget() {
  let best = {score: Infinity, ori: orientations[0], x: px, z: pz, y: py};
  for (const ori of orientations) {
    const maxX = W - Math.max(...ori.map(c => c[0])) - 1;
    const maxZ = D - Math.max(...ori.map(c => c[2])) - 1;
    for (let x = 0; x <= maxX; x++) {
      for (let z = 0; z <= maxZ; z++) {
        let y = H - 1;
        while (y >= 0 && canPlace(ori, x, y, z)) y--;
        y++;
        if (y < 0 || !canPlace(ori, x, y, z)) continue;
        const sim = grid.map(layer => layer.map(row => row.slice()));
        for (const c of ori) sim[y + c[1]][z + c[2]][x + c[0]] = 1;
        let height = 0, holes = 0;
        for (let xi = 0; xi < W; xi++) {
          for (let zi = 0; zi < D; zi++) {
            let filled = false;
            for (let yi = 0; yi < H; yi++) {
              if (sim[yi][zi][xi]) {
                filled = true;
                height += (H - yi);
              } else if (filled) {
                holes++;
              }
            }
          }
        }
        const score = height + holes * 5;
        if (score < best.score) {
          best = {score, ori, x, z, y};
        }
      }
    }
  }
  target = best;
}

function canPlace(ori, x, y, z) {
  return ori.every(c => {
    const X = x + c[0], Y = y + c[1], Z = z + c[2];
    return X >= 0 && X < W && Z >= 0 && Z < D &&
           Y >= 0 && Y < H && !grid[Y][Z][X];
  });
}

function place(ori, x, y, z) {
  for (const c of ori) grid[y + c[1]][z + c[2]][x + c[0]] = 1;
}

function clearLayers() {
  let cleared = 0;
  grid = grid.filter(layer => {
    if (layer.every(row => row.every(v => v))) {
      cleared++;
      return false;
    }
    return true;
  });
  while (grid.length < H) grid.push(
    Array.from({length:D}, () => Array(W).fill(0))
  );
  score += cleared * 100;
  info.textContent = `Score: ${score}`;
}

function step() {
  if (piece !== target.ori) {
    piece = target.ori;
    orientations = genOrientations(piece);
    return true;
  }
  if (px < target.x) { px++; return true; }
  if (px > target.x) { px--; return true; }
  if (pz < target.z) { pz++; return true; }
  if (pz > target.z) { pz--; return true; }
  if (py > target.y) { py--; return true; }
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
        if (grid[y][z][x])
          drawCube(x, y, z, '#00aaaa');
  for (const c of target.ori)
    drawCube(target.x + c[0], target.y + c[1], target.z + c[2], 'rgba(255,255,255,0.3)');
  for (const c of piece)
    drawCube(px + c[0], py + c[1], pz + c[2], '#ffaa00');
}
