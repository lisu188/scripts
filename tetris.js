const RX=[[1,0,0],[0,0,-1],[0,1,0]],RY=[[0,0,1],[0,1,0],[-1,0,0]],RZ=[[0,-1,0],[1,0,0],[0,0,1]];
function matMul(m,v){return[m[0][0]*v[0]+m[0][1]*v[1]+m[0][2]*v[2],m[1][0]*v[0]+m[1][1]*v[1]+m[1][2]*v[2],m[2][0]*v[0]+m[2][1]*v[1]+m[2][2]*v[2]];}
function rotateAll(s,m){return s.map(p=>matMul(m,p));}
function genOrientations(s){const seen=new Set(),out=[],q=[s];while(q.length){const c=q.pop(),k=c.map(p=>p.join(',')).sort().join(';');if(seen.has(k))continue;seen.add(k);out.push(c);for(const R of[RX,RY,RZ])q.push(rotateAll(c,R));}return out;}
const W=6,D=6,H=12,CELL=20,SPEED=300;
const SHAPES=[
    [[0,0,0],[1,0,0],[2,0,0],[3,0,0]],
    [[0,0,0],[1,0,0],[0,1,0],[1,1,0]],
    [[0,0,0],[1,0,0],[2,0,0],[0,1,0]],
    [[0,0,0],[1,0,0],[2,0,0],[1,1,0]],
    [[0,0,0],[1,0,0],[1,1,0],[2,1,0]],
    [[0,0,0],[0,1,0],[0,2,0],[1,2,0]],
    [[1,0,0],[1,1,0],[1,2,0],[0,2,0]],
    [[0,0,0],[1,0,0],[0,1,0],[0,0,1]]
];
function norm(s){const mx=Math.min(...s.map(p=>p[0])),my=Math.min(...s.map(p=>p[1])),mz=Math.min(...s.map(p=>p[2]));return s.map(p=>[p[0]-mx,p[1]-my,p[2]-mz]);}
let grid=[],score=0,ctx=null,info=null,originX=0,originY=0,yaw=-Math.PI/4,pitch=Math.PI/6,piece=[],orientations=[],target=null,px=0,py=0,pz=0,last=0;
function reset(){grid=Array.from({length:H},()=>Array.from({length:D},()=>Array(W).fill(0)));score=0;spawn();}
function initCanvas(){const cv=document.getElementById('c');const rs=()=>{cv.width=innerWidth;cv.height=innerHeight;originX=cv.width/2;originY=H*CELL+50;};rs();ctx=cv.getContext('2d');addEventListener('resize',rs);addEventListener('keydown',e=>{if(e.key==='ArrowLeft')yaw-=Math.PI/12;else if(e.key==='ArrowRight')yaw+=Math.PI/12;else if(e.key==='ArrowUp')pitch=Math.min(Math.PI/2,pitch+Math.PI/12);else if(e.key==='ArrowDown')pitch=Math.max(-Math.PI/2,pitch-Math.PI/12);});requestAnimationFrame(loop);}
function setView(y,p,ox=originX,oy=originY){yaw=y;pitch=p;originX=ox;originY=oy;}
function project(x,y,z){const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);const x1=cy*x-sy*z,z1=sy*x+cy*z,y1=cp*y-sp*z1;return[x1*CELL+originX,-y1*CELL+originY];}
function shade(c,f){const r=parseInt(c.slice(1,3),16)*f|0,g=parseInt(c.slice(3,5),16)*f|0,b=parseInt(c.slice(5,7),16)*f|0;return`rgb(${r},${g},${b})`;}
function drawFace(p,col){ctx.fillStyle=col;ctx.beginPath();ctx.moveTo(p[0][0],p[0][1]);for(let i=1;i<p.length;i++)ctx.lineTo(p[i][0],p[i][1]);ctx.closePath();ctx.fill();}
function drawCube(x,y,z,col){const a=project(x,y,z),b=project(x+1,y,z),c=project(x+1,y,z+1),d=project(x,y,z+1),e=project(x,y+1,z),f=project(x+1,y+1,z),g=project(x+1,y+1,z+1),h=project(x,y+1,z+1);drawFace([e,f,g,h],shade(col,1));drawFace([e,h,d,a],shade(col,0.8));drawFace([f,g,c,b],shade(col,0.6));}
function spawn(){piece=SHAPES[Math.random()*SHAPES.length|0].map(p=>p.slice());orientations=genOrientations(piece).map(norm);px=Math.floor((W-Math.max(...piece.map(p=>p[0]))-1)/2);py=H-1-Math.max(...piece.map(p=>p[1]));pz=Math.floor((D-Math.max(...piece.map(p=>p[2]))-1)/2);computeTarget();}
function canPlace(o,x,y,z){return o.every(p=>{const X=x+p[0],Y=y+p[1],Z=z+p[2];return X>=0&&X<W&&Z>=0&&Z<D&&Y>=0&&Y<H&&!grid[Y][Z][X];});}
function place(o,x,y,z){for(const p of o)grid[y+p[1]][z+p[2]][x+p[0]]=1;}
function clearLayers(){let c=0;grid=grid.filter(l=>{if(l.every(r=>r.every(v=>v))){c++;return false;}return true;});while(grid.length<H)grid.push(Array.from({length:D},()=>Array(W).fill(0)));score+=c*100;if(info)info.textContent=`Score: ${score}`;}
function computeTarget(){let best={score:Infinity,ori:orientations[0],x:px,z:pz,y:py};for(const ori of orientations){const maxX=W-Math.max(...ori.map(p=>p[0]))-1,maxZ=D-Math.max(...ori.map(p=>p[2]))-1;for(let x=0;x<=maxX;x++)for(let z=0;z<=maxZ;z++){let y=H-1;while(y>=0&&canPlace(ori,x,y,z))y--;y++;if(y<0||!canPlace(ori,x,y,z))continue;const sim=grid.map(l=>l.map(r=>r.slice()));for(const p of ori)sim[y+p[1]][z+p[2]][x+p[0]]=1;let cle=0;const compact=sim.filter(l=>{if(l.every(r=>r.every(v=>v))){cle++;return false;}return true;});while(compact.length<H)compact.push(Array.from({length:D},()=>Array(W).fill(0)));let holes=0,heights=[];for(let xi=0;xi<W;xi++)for(let zi=0;zi<D;zi++){let filled=false,h=0;for(let yi=0;yi<H;yi++){if(compact[yi][zi][xi]){filled=true;h=H-yi;}else if(filled)holes++;}heights.push(h);}const maxH=Math.max(...heights);let bump=0,idx=0;for(let xi=0;xi<W;xi++)for(let zi=0;zi<D;zi++,idx++){if(xi<W-1)bump+=Math.abs(heights[idx]-heights[idx+D]);if(zi<D-1)bump+=Math.abs(heights[idx]-heights[idx+1]);}const s=heights.reduce((a,b)=>a+b,0)+holes*5+bump+maxH*20-cle*50;if(s<best.score)best={score:s,ori,x,z,y};}}target=best;}
function step(){if(piece!==target.ori){piece=target.ori;return true;}if(px<target.x){px++;return true;}if(px>target.x){px--;return true;}if(pz<target.z){pz++;return true;}if(pz>target.z){pz--;return true;}if(py>target.y){py--;return true;}place(piece,px,py,pz);clearLayers();spawn();return canPlace(piece,px,py,pz);}
function render(){ctx.clearRect(0,0,ctx.canvas.width,ctx.canvas.height);for(let y=0;y<H;y++)for(let z=0;z<D;z++)for(let x=0;x<W;x++)if(grid[y][z][x])drawCube(x,y,z,'#00aaaa');for(const p of target.ori)drawCube(target.x+p[0],target.y+p[1],target.z+p[2],'rgba(255,255,255,0.3)');for(const p of piece)drawCube(px+p[0],py+p[1],pz+p[2],'#ffaa00');}
function loop(t){if(t-last>SPEED){last=t;if(!step()){alert(`Game Over! Score ${score}`);return;}render();}requestAnimationFrame(loop);}
function runHeadless(max=10000,d=false){reset();let s=0;while(s<max&&step())s++;return d?{score,steps:s}:score;}
if(typeof document!=='undefined'){info=document.getElementById('info');initCanvas();reset();}
export{RX,RY,RZ,matMul,rotateAll,genOrientations,project,shade,setView,runHeadless,CELL};
