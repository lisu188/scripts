import test from'node:test';
import assert from'node:assert/strict';
import{RX,matMul,rotateAll,genOrientations,project,shade,setView,CELL,runHeadless}from'./tetris.js';
test('matMul',()=>{assert.deepStrictEqual(matMul(RX,[0,1,0]),[0,0,1]);});
test('rotateAll',()=>{const s=[[1,0,0],[0,1,0]];assert.deepStrictEqual(rotateAll(s,RX),s.map(p=>matMul(RX,p)));});
test('genOrientations unique',()=>{const s=[[0,0,0],[1,0,0]];const o=genOrientations(s);const k=new Set(o.map(p=>p.map(c=>c.join(',')).sort().join(';')));assert.equal(o.length,k.size);});
test('project',()=>{setView(0,0,0,0);assert.deepStrictEqual(project(1,0,0),[CELL,0]);});
test('shade',()=>{assert.equal(shade('#808080',0.5),'rgb(64,64,64)');});
test('headless quick',()=>{const r=runHeadless(20,true);assert.equal(r.steps,20);});
