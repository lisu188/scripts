/* ───── CONFIG ─────────────────────────────────────────── */
const DEBUG = true,
  LOG_EVERY = 20; // tracing
const W = 6,
  D = 6,
  H = 12,
  SPEED = 150,
  CELL = 20;

/* ───── QUICK LOG HELPERS ───────────────────────────────── */
const d = (...a) => DEBUG && console.log(...a);
const grp = (l) => DEBUG && console.group(l);
const end = () => DEBUG && console.groupEnd();

/* ───── LINEAR ALGEBRA ─────────────────────────────────── */
const RX = [
    [1, 0, 0],
    [0, 0, -1],
    [0, 1, 0],
  ],
  RY = [
    [0, 0, 1],
    [0, 1, 0],
    [-1, 0, 0],
  ],
  RZ = [
    [0, -1, 0],
    [1, 0, 0],
    [0, 0, 1],
  ];
const mul = (m, v) => [
  m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
  m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
  m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
];
const rot = (s, M) => s.map((p) => mul(M, p));
const norm = (s) => {
  const ox = Math.min(...s.map((p) => p[0])),
    oy = Math.min(...s.map((p) => p[1])),
    oz = Math.min(...s.map((p) => p[2]));
  return s.map((p) => [p[0] - ox, p[1] - oy, p[2] - oz]);
};
const orientations = (s) => {
  const out = [],
    seen = new Set(),
    q = [norm(s)];
  while (q.length) {
    const c = q.pop(),
      k = c
        .map((p) => p.join(","))
        .sort()
        .join(";");
    if (seen.has(k)) continue;
    seen.add(k);
    out.push(c);
    for (const M of [RX, RY, RZ]) q.push(norm(rot(c, M)));
  }
  return out;
};

/* ───── SHAPES (all 8 tetracubes) ───────────────────────── */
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
  [
    [0, 0, 0],
    [0, 1, 0],
    [0, 2, 0],
    [1, 2, 0],
  ],
  [
    [0, 0, 0],
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ],
];

/* ───── GLOBAL STATE ─────────────────────────────────────── */
let grid = Array.from({ length: H }, () =>
  Array.from({ length: D }, () => Array(W).fill(0)),
);
let piece,
  px,
  py,
  pz,
  opts,
  target,
  score = 0,
  evalCnt = 0;
let ctx,
  originX,
  originY,
  yaw = -Math.PI / 4,
  pitch = Math.PI / 6,
  info,
  last = 0;

/* ───── PROJECTION / RENDER PRIMS ───────────────────────── */
function project(x, y, z) {
  const cy = Math.cos(yaw),
    sy = Math.sin(yaw),
    cp = Math.cos(pitch),
    sp = Math.sin(pitch);
  const X = cy * x - sy * z,
    Z = sy * x + cy * z,
    Y = cp * y - sp * Z;
  const ox = originX ?? 0,
    oy = originY ?? 0;
  return { sx: X * CELL + ox, sy: -Y * CELL + oy, depth: Z + Y * 0.3 };
}

function shade(hex, f) {
  const r = (parseInt(hex.slice(1, 3), 16) * f) | 0,
    g = (parseInt(hex.slice(3, 5), 16) * f) | 0,
    b = (parseInt(hex.slice(5, 7), 16) * f) | 0;
  return `rgb(${r},${g},${b})`;
}

function drawCube(x, y, z, col) {
  const p = project;
  const a = p(x, y, z),
    b = p(x + 1, y, z),
    c = p(x + 1, y, z + 1),
    d = p(x, y, z + 1),
    e = p(x, y + 1, z),
    f = p(x + 1, y + 1, z),
    g = p(x + 1, y + 1, z + 1),
    h = p(x, y + 1, z + 1);

  const faces = [
    { pts: [e, f, g, h], c: shade(col, 1) }, // top
    { pts: [e, h, d, a], c: shade(col, 0.8) }, // left
    { pts: [f, g, c, b], c: shade(col, 0.6) }, // right
  ];
  faces.forEach((F) => {
    ctx.fillStyle = F.c;
    ctx.beginPath();
    ctx.moveTo(F.pts[0].sx, F.pts[0].sy);
    F.pts.slice(1).forEach((p) => ctx.lineTo(p.sx, p.sy));
    ctx.closePath();
    ctx.fill();
  });
}

/* ───── COLLISION HELPERS ───────────────────────────────── */
const canPlace = (o, x, y, z) =>
  o.every((c) => {
    const X = x + c[0],
      Y = y + c[1],
      Z = z + c[2];
    return (
      X >= 0 && X < W && Z >= 0 && Z < D && Y >= 0 && Y < H && !grid[Y][Z][X]
    );
  });
const lockPiece = (o, x, y, z) =>
  o.forEach((c) => (grid[y + c[1]][z + c[2]][x + c[0]] = 1));

/* ───── SPAWN PIECE (start just above highest stack) ─────── */
function spawn() {
  const idx = (Math.random() * SHAPES.length) | 0;
  piece = SHAPES[idx].map((c) => c.slice());
  opts = orientations(piece);
  px = Math.floor((W - Math.max(...piece.map((c) => c[0])) - 1) / 2);
  pz = Math.floor((D - Math.max(...piece.map((c) => c[2])) - 1) / 2);
  py = 0;
  while (py + 1 < H && canPlace(piece, px, py + 1, pz)) ++py;

  grp(`SPAWN #${idx}`);
  pickTarget();
  end();
}

/* ───── HEURISTIC SEARCH ─────────────────────────────────── */
function pickTarget() {
  grp("EVAL");
  let best = { score: 1 / 0, ori: opts[0], x: px, z: pz, y: py };
  for (const o of opts) {
    const maxX = W - Math.max(...o.map((c) => c[0])) - 1,
      maxZ = D - Math.max(...o.map((c) => c[2])) - 1;
    for (let x = 0; x <= maxX; x++)
      for (let z = 0; z <= maxZ; z++) {
        let y = 0;
        while (y + 1 < H && canPlace(o, x, y + 1, z)) y++;
        if (!canPlace(o, x, y, z)) continue;

        const sim = grid.map((l) => l.map((r) => r.slice()));
        o.forEach((c) => (sim[y + c[1]][z + c[2]][x + c[0]] = 1));

        /* features */
        let cleared = 0;
        const compact = sim.filter((l) => {
          if (l.every((r) => r.every((v) => v))) {
            cleared++;
            return false;
          }
          return true;
        });
        while (compact.length < H)
          compact.unshift(Array.from({ length: D }, () => Array(W).fill(0)));

        const heights = [],
          holes = compact.reduce(
            (a, l) => a + l.reduce((b, r) => b + r.filter((v) => !v).length, 0),
            0,
          );
        for (let xi = 0; xi < W; xi++)
          for (let zi = 0; zi < D; zi++) {
            let h = 0;
            for (let yi = 0; yi < H; yi++) {
              if (compact[yi][zi][xi]) {
                h = H - yi;
                break;
              }
            }
            heights.push(h);
          }
        const totalH = heights.reduce((a, b) => a + b, 0),
          mean = totalH / heights.length,
          sd = Math.sqrt(
            heights.reduce((s, h) => s + (h - mean) ** 2, 0) / heights.length,
          ),
          maxH = Math.max(...heights);
        let bump = 0,
          idx = 0;
        for (let xi = 0; xi < W; xi++)
          for (let zi = 0; zi < D; zi++, idx++) {
            if (xi < W - 1) bump += Math.abs(heights[idx] - heights[idx + D]);
            if (zi < D - 1) bump += Math.abs(heights[idx] - heights[idx + 1]);
          }

        const surfaceY = y; // NEW, penalise high drops
        const score =
          0.51 * totalH +
          0.18 * bump +
          0.36 * holes +
          0.25 * sd +
          0.4 * maxH -
          0.76 * cleared +
          2.0 * surfaceY; // heavy bias lower is better

        if (++evalCnt % LOG_EVERY === 0)
          d("eval", evalCnt, {
            x,
            z,
            y,
            score: score.toFixed(1),
            holes,
            surfaceY,
          });

        if (score < best.score) best = { score, ori: o, x, z, y };
      }
  }
  target = best;
  d("BEST", best);
  end();
}

/* ───── AI STEP ───────────────────────────────────────────── */
function step() {
  grp("PATH");
  let moved = false;
  if (piece !== target.ori) {
    piece = target.ori;
    moved = true;
    d("rotate");
  }
  if (px < target.x) {
    ++px;
    moved = true;
    d("+x");
  } else if (px > target.x) {
    --px;
    moved = true;
    d("-x");
  }
  if (pz < target.z) {
    ++pz;
    moved = true;
    d("+z");
  } else if (pz > target.z) {
    --pz;
    moved = true;
    d("-z");
  }
  if (py < target.y) {
    ++py;
    moved = true;
    d("+y");
  } else if (py > target.y) {
    --py;
    moved = true;
    d("-y");
  }
  if (moved) {
    end();
    return true;
  }

  /* landed */
  lockPiece(piece, px, py, pz);
  d("LOCK", { px, py, pz });
  let cleared = 0;
  grid = grid.filter((l) => {
    if (l.every((r) => r.every((v) => v))) {
      ++cleared;
      return false;
    }
    return true;
  });
  while (grid.length < H)
    grid.unshift(Array.from({ length: D }, () => Array(W).fill(0)));
  if (cleared) {
    d("CLEAR", cleared);
    score += cleared * 100;
  }
  if (info) info.textContent = `Score: ${score}`;
  end();
  grp("LOCK/CLEAR");
  spawn();
  end();
  return canPlace(piece, px, py, pz);
}

/* ───── RENDER with DEPTH SORT ───────────────────────────── */
function render() {
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  const all = [];
  for (let y = 0; y < H; y++)
    for (let z = 0; z < D; z++)
      for (let x = 0; x < W; x++)
        if (grid[y][z][x])
          all.push({
            x,
            y,
            z,
            col: "#00aaaa",
          });
  target.ori.forEach((c) =>
    all.push({
      x: target.x + c[0],
      y: target.y + c[1],
      z: target.z + c[2],
      col: "rgba(255,255,255,0.3)",
    }),
  );
  piece.forEach((c) =>
    all.push({ x: px + c[0], y: py + c[1], z: pz + c[2], col: "#ffaa00" }),
  );

  all.sort(
    (a, b) => project(a.x, a.y, a.z).depth - project(b.x, b.y, b.z).depth,
  );

  all.forEach((c) => drawCube(c.x, c.y, c.z, c.col));
}

/* ───── BOOT (browser) ───────────────────────────────────── */
if (typeof document !== "undefined") {
  info = document.getElementById("info");
  const canvas = document.getElementById("c");
  const resize = () => {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    originX = canvas.width / 2;
    originY = H * CELL + 40;
  };
  resize();
  ctx = canvas.getContext("2d");
  window.addEventListener("resize", resize);
  window.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") yaw -= Math.PI / 12;
    else if (e.key === "ArrowRight") yaw += Math.PI / 12;
    else if (e.key === "ArrowUp")
      pitch = Math.min(Math.PI / 2, pitch + Math.PI / 12);
    else if (e.key === "ArrowDown")
      pitch = Math.max(-Math.PI / 2, pitch - Math.PI / 12);
  });
  spawn();
  render();
  requestAnimationFrame(function loop(t) {
    requestAnimationFrame(loop);
    if (t - last > SPEED) {
      last = t;
      if (!step()) {
        alert(`Game Over! Score ${score}`);
        return;
      }
      render();
    }
  });
}

/* ───── HEADLESS EXPORTS ─────────────────────────────────── */
function runHeadless(max = 5e3) {
  grid = Array.from({ length: H }, () =>
    Array.from({ length: D }, () => Array(W).fill(0)),
  );
  score = 0;
  spawn();
  let s = 0;
  while (s < max && step()) ++s;
  return score;
}

export { project, shade, runHeadless, CELL };
