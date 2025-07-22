const W = 6, D = 6, H = 12;
const SHAPES = [
    [[0,0,0],[1,0,0],[2,0,0],[3,0,0]],
    [[0,0,0],[1,0,0],[0,0,1],[1,0,1]],
    [[0,0,0],[1,0,0],[2,0,0],[0,1,0]],
    [[0,0,0],[1,0,0],[2,0,0],[1,1,0]],
    [[0,0,0],[1,0,0],[1,1,0],[2,1,0]],
    [[0,0,0],[0,0,1],[0,1,1],[0,1,2]]
];

const RX=[[1,0,0],[0,0,-1],[0,1,0]];
const RY=[[0,0,1],[0,1,0],[-1,0,0]];
const RZ=[[0,-1,0],[1,0,0],[0,0,1]];

function matMul(m,p){
    return [
        m[0][0]*p[0] + m[0][1]*p[1] + m[0][2]*p[2],
        m[1][0]*p[0] + m[1][1]*p[1] + m[1][2]*p[2],
        m[2][0]*p[0] + m[2][1]*p[1] + m[2][2]*p[2]
    ];
}

function rotateAll(shape,m){
    return shape.map(c=>matMul(m,c));
}

function genOrientations(shape){
    const seen=new Set(),out=[],queue=[shape];
    while(queue.length){
        const s=queue.pop();
        const key=s.map(c=>c.join(',')).sort().join(';');
        if(seen.has(key)) continue;
        seen.add(key);out.push(s);
        queue.push(rotateAll(s,RX),rotateAll(s,RY),rotateAll(s,RZ));
    }
    return out;
}

function makeGrid(){
    return Array.from({length:H},()=>Array.from({length:D},()=>Array(W).fill(0)));
}

function canPlace(grid,ori,x,y,z){
    return ori.every(c=>{
        const X=x+c[0],Y=y+c[1],Z=z+c[2];
        return X>=0&&X<W&&Z>=0&&Z<D&&Y>=0&&Y<H&&!grid[Y][Z][X];
    });
}

function place(grid,ori,x,y,z){
    for(const c of ori) grid[y+c[1]][z+c[2]][x+c[0]]=1;
}

function clearLayers(grid){
    let cleared=0;
    const filtered = grid.filter(layer=>{
        if(layer.every(row=>row.every(v=>v))){
            cleared++;return false;
        }
        return true;
    });
    while(filtered.length<H) filtered.push(Array.from({length:D},()=>Array(W).fill(0)));
    return {grid:filtered,cleared};
}

const api = {W,D,H,SHAPES,genOrientations,makeGrid,canPlace,place,clearLayers};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
}
if (typeof window !== 'undefined') {
    window.Tetris = api;
}

