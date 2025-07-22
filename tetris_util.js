export const RX = [[1,0,0],[0,0,-1],[0,1,0]];
export const RY = [[0,0,1],[0,1,0],[-1,0,0]];
export const RZ = [[0,-1,0],[1,0,0],[0,0,1]];

export function matMul(m, p) {
    return [
        m[0][0]*p[0] + m[0][1]*p[1] + m[0][2]*p[2],
        m[1][0]*p[0] + m[1][1]*p[1] + m[1][2]*p[2],
        m[2][0]*p[0] + m[2][1]*p[1] + m[2][2]*p[2]
    ];
}

export function rotateAll(shape, m) {
    return shape.map(c => matMul(m, c));
}

export function genOrientations(shape) {
    const seen = new Set();
    const out = [];
    const queue = [shape];
    while (queue.length) {
        const s = queue.pop();
        const key = s.map(c => c.join(',')).sort().join(';');
        if (seen.has(key)) continue;
        seen.add(key);
        out.push(s);
        queue.push(rotateAll(s, RX), rotateAll(s, RY), rotateAll(s, RZ));
    }
    return out;
}
