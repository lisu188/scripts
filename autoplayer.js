import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const { W, D, H, SHAPES, genOrientations, makeGrid, canPlace, place, clearLayers } = window.Tetris;
const CELL = 1, SPEED = 300;

let scene, camera, renderer, controls, group;
let ghostMat;
let grid = makeGrid();
let piece, px, py, pz, orientations, target;
let score = 0;
const info = document.getElementById('info');

init();
spawn();
render();
let last = 0;
requestAnimationFrame(loop);

function loop(t){
    requestAnimationFrame(loop);
    if(t - last > SPEED){
        last = t;
        if(!step()){
            alert(`Game Over! Score ${score}`);
            return;
        }
        render();
    }
}

function init(){
    renderer = new THREE.WebGLRenderer({canvas:document.getElementById('c'), antialias:true});
    renderer.setSize(window.innerWidth, window.innerHeight);
    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(50, window.innerWidth/window.innerHeight, 0.1, 100);
    camera.position.set(W, H, D*2);
    controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(W/2, H/2, D/2);
    controls.update();
    scene.add(new THREE.AmbientLight(0x888888));
    const L = new THREE.DirectionalLight(0xffffff, 1);
    L.position.set(1,1,1);
    scene.add(L);
    group = new THREE.Group();
    scene.add(group);
    ghostMat = new THREE.MeshStandardMaterial({color:0x444444, transparent:true, opacity:0.3});
}

function spawn(){
    piece = SHAPES[Math.random()*SHAPES.length|0].map(r=>r.slice());
    orientations = genOrientations(piece);
    px = Math.floor((W - Math.max(...piece.map(c=>c[0])) - 1)/2);
    py = H - 1;
    pz = Math.floor((D - Math.max(...piece.map(c=>c[2])) - 1)/2);
    computeTarget();
}

function computeTarget(){
    let best = {score:Infinity, ori:orientations[0], x:px, z:pz, y:py};
    for(const ori of orientations){
        const maxX = W - Math.max(...ori.map(c=>c[0])) - 1;
        const maxZ = D - Math.max(...ori.map(c=>c[2])) - 1;
        for(let x=0;x<=maxX;x++){
            for(let z=0;z<=maxZ;z++){
                let y = H-1;
                while(y>=0 && canPlace(grid, ori, x, y, z)) y--;
                y++;
                if(y<0 || !canPlace(grid, ori, x, y, z)) continue;
                const sim = grid.map(layer=>layer.map(row=>row.slice()));
                for(const c of ori) sim[y+c[1]][z+c[2]][x+c[0]] = 1;
                let height=0, holes=0;
                for(let xi=0; xi<W; xi++){
                    for(let zi=0; zi<D; zi++){
                        let filled=false;
                        for(let yi=0; yi<H; yi++){
                            if(sim[yi][zi][xi]){
                                filled=true;
                                height += (H-yi);
                            }else if(filled){
                                holes++;
                            }
                        }
                    }
                }
                const score = height + holes*5;
                if(score < best.score){
                    best = {score, ori, x, z, y};
                }
            }
        }
    }
    target = best;
}

function step(){
    if(piece !== target.ori){
        piece = target.ori;
        orientations = genOrientations(piece);
        return true;
    }
    if(px < target.x){ px++; return true; }
    if(px > target.x){ px--; return true; }
    if(pz < target.z){ pz++; return true; }
    if(pz > target.z){ pz--; return true; }
    if(py > target.y){ py--; return true; }
    place(grid, piece, px, py, pz);
    const res = clearLayers(grid);
    grid = res.grid;
    score += res.cleared * 100;
    info.textContent = `Score: ${score}`;
    spawn();
    return canPlace(grid, piece, px, py, pz);
}

function render(){
    group.clear();
    const geom = new THREE.BoxGeometry(CELL*0.9, CELL*0.9, CELL*0.9);
    const matG = new THREE.MeshStandardMaterial({color:0x00aaaa});
    for(let y=0;y<H;y++)for(let z=0;z<D;z++)for(let x=0;x<W;x++){
        if(grid[y][z][x]){
            const m = new THREE.Mesh(geom, matG);
            m.position.set(x+0.5, y+0.5, z+0.5);
            group.add(m);
        }
    }
    const matP = new THREE.MeshStandardMaterial({color:0xffaa00});
    const matT = ghostMat;
    for(const c of target.ori){
        const m = new THREE.Mesh(geom, matT);
        m.position.set(target.x+c[0]+0.5, target.y+c[1]+0.5, target.z+c[2]+0.5);
        group.add(m);
    }
    for(const c of piece){
        const m = new THREE.Mesh(geom, matP);
        m.position.set(px+c[0]+0.5, py+c[1]+0.5, pz+c[2]+0.5);
        group.add(m);
    }
    renderer.render(scene, camera);
}
