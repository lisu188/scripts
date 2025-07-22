const assert = require('assert');
const {
  W,D,H,genOrientations,makeGrid,canPlace,place,clearLayers
} = require('../tetris');

function linePiece(){
  return [[0,0,0],[1,0,0],[2,0,0],[3,0,0]];
}

describe('tetris helpers', ()=>{
  it('generates multiple orientations for line piece', ()=>{
    const ori = genOrientations(linePiece());
    // Should include orientation along y and z axes
    const hasY = ori.some(o=>o.some(c=>c[1]!==0));
    const hasZ = ori.some(o=>o.some(c=>c[2]!==0));
    assert.ok(hasY && hasZ);
  });

  it('can place piece on empty grid', ()=>{
    const grid = makeGrid();
    const ori = linePiece();
    assert.ok(canPlace(grid, ori, 0,0,0));
  });

  it('clears filled layers', ()=>{
    let grid = makeGrid();
    for(let z=0;z<D;z++) for(let x=0;x<W;x++) grid[0][z][x]=1;
    const res = clearLayers(grid);
    assert.equal(res.cleared,1);
    assert.equal(res.grid.length,H);
  });
});
