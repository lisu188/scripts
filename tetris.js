// 3D Tetris with 3D-aware autoplayer
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RX, RY, RZ, matMul, rotateAll, genOrientations } from './tetris_util.js';

const W=6, D=6, H=12, CELL=1, SPEED=300;
const SHAPES=[
    [[0,0,0],[1,0,0],[2,0,0],[3,0,0]],
    [[0,0,0],[1,0,0],[0,0,1],[1,0,1]],
    [[0,0,0],[1,0,0],[2,0,0],[0,1,0]],
    [[0,0,0],[1,0,0],[2,0,0],[1,1,0]],
    [[0,0,0],[1,0,0],[1,1,0],[2,1,0]],
    [[0,0,0],[0,0,1],[0,1,1],[0,1,2]]
];


let scene,camera,renderer,controls,group;
let ghostMat;
let grid=Array.from({length:H},()=>Array.from({length:D},()=>Array(W).fill(0)));
let piece,px,py,pz,orientations,target;
let score=0;
const info=document.getElementById('info');

init();
spawn();
render();

let last=0;
function loop(t){
    requestAnimationFrame(loop);
    if(t-last>SPEED){
        last=t;
        if(!step()){
            alert('Game Over! Score '+score);
            return;
        }
        render();
    }
}
requestAnimationFrame(loop);

function init(){
    renderer=new THREE.WebGLRenderer({canvas:document.getElementById('c'),antialias:true});
    renderer.setSize(window.innerWidth,window.innerHeight);
    scene=new THREE.Scene();
    camera=new THREE.PerspectiveCamera(50,window.innerWidth/window.innerHeight,0.1,100);
    camera.position.set(W,H,D*2);
    controls=new OrbitControls(camera,renderer.domElement);
    controls.target.set(W/2,H/2,D/2);
    controls.update();
    scene.add(new THREE.AmbientLight(0x888888));
    const L=new THREE.DirectionalLight(0xffffff,1);
    L.position.set(1,1,1);
    scene.add(L);
    group=new THREE.Group();
    scene.add(group);
    ghostMat=new THREE.MeshStandardMaterial({color:0x444444,transparent:true,opacity:0.3});
}

function spawn(){
    piece=SHAPES[Math.random()*SHAPES.length|0].map(r=>r.slice());
    orientations=genOrientations(piece);
    px=Math.floor((W-Math.max(...piece.map(c=>c[0]))-1)/2);
    py=H-1;
    pz=Math.floor((D-Math.max(...piece.map(c=>c[2]))-1)/2);
    computeTarget();
}

function computeTarget(){
    let best={score:Infinity,ori:orientations[0],x:px,z:pz,y:py};

    function evaluate(sim){
        const heights=Array.from({length:W},()=>Array(D).fill(0));
        let holes=0;
        for(let xi=0;xi<W;xi++){
            for(let zi=0;zi<D;zi++){
                let filled=false;
                for(let yi=0;yi<H;yi++){
                    if(sim[yi][zi][xi]){
                        if(!filled) heights[xi][zi]=H-yi;
                        filled=true;
                    }else if(filled){
                        holes++;
                    }
                }
            }
        }
        const flat=heights.flat();
        const maxH=Math.max(...flat);
        const totalH=flat.reduce((a,b)=>a+b,0);
        let bump=0;
        for(let xi=0;xi<W;xi++){
            for(let zi=0;zi<D;zi++){
                if(xi<W-1) bump+=Math.abs(heights[xi][zi]-heights[xi+1][zi]);
                if(zi<D-1) bump+=Math.abs(heights[xi][zi]-heights[xi][zi+1]);
            }
        }
        return maxH*2+totalH+holes*100+bump*5;
    }

    for(const ori of orientations){
        const maxX=W-Math.max(...ori.map(c=>c[0]))-1;
        const maxZ=D-Math.max(...ori.map(c=>c[2]))-1;
        for(let x=0;x<=maxX;x++){
            for(let z=0;z<=maxZ;z++){
                let y=H-1;
                while(y>=0 && canPlace(ori,x,y,z)) y--;
                y++;
                if(y<0||!canPlace(ori,x,y,z)) continue;
                const sim=grid.map(layer=>layer.map(row=>row.slice()));
                for(const c of ori) sim[y+c[1]][z+c[2]][x+c[0]]=1;
                // clear completed layers in simulation
                let layers=sim.filter(layer=>!layer.every(row=>row.every(v=>v)));
                while(layers.length<H) layers.push(Array.from({length:D},()=>Array(W).fill(0)));
                const score=evaluate(layers);
                if(score<best.score){
                    best={score,ori,x,z,y};
                }
            }
        }
    }
    target=best;
}

function canPlace(ori,x,y,z){
    return ori.every(c=>{
        const X=x+c[0], Y=y+c[1], Z=z+c[2];
        return X>=0&&X<W&&Z>=0&&Z<D&&Y>=0&&Y<H&&!grid[Y][Z][X];
    });
}

function place(ori,x,y,z){
    for(const c of ori) grid[y+c[1]][z+c[2]][x+c[0]]=1;
}

function clearLayers(){
    let cleared=0;
    grid=grid.filter(layer=>{
        if(layer.every(row=>row.every(v=>v))){
            cleared++;
            return false;
        }
        return true;
    });
    while(grid.length<H) grid.push(Array.from({length:D},()=>Array(W).fill(0)));
    score+=cleared*100;
    info.textContent=`Score: ${score}`;
}

function step(){
    if(piece!==target.ori){
        piece=target.ori;
        orientations=genOrientations(piece);
        return true;
    }
    if(px<target.x){px++;return true;}
    if(px>target.x){px--;return true;}
    if(pz<target.z){pz++;return true;}
    if(pz>target.z){pz--;return true;}
    if(py>target.y){py--;return true;}
    place(piece,px,py,pz);
    clearLayers();
    spawn();
    return canPlace(piece,px,py,pz);
}

function render(){
    group.clear();
    const geom=new THREE.BoxGeometry(CELL*0.9,CELL*0.9,CELL*0.9);
    const matG=new THREE.MeshStandardMaterial({color:0x00aaaa});
    for(let y=0;y<H;y++)for(let z=0;z<D;z++)for(let x=0;x<W;x++){
        if(grid[y][z][x]){
            const m=new THREE.Mesh(geom,matG);
            m.position.set(x+0.5,y+0.5,z+0.5);
            group.add(m);
        }
    }
    const matP=new THREE.MeshStandardMaterial({color:0xffaa00});
    const matT=ghostMat;
    for(const c of target.ori){
        const m=new THREE.Mesh(geom,matT);
        m.position.set(target.x+c[0]+0.5,target.y+c[1]+0.5,target.z+c[2]+0.5);
        group.add(m);
    }
    for(const c of piece){
        const m=new THREE.Mesh(geom,matP);
        m.position.set(px+c[0]+0.5,py+c[1]+0.5,pz+c[2]+0.5);
        group.add(m);
    }
    renderer.render(scene,camera);
}
