/* Original, dependency-free orthographic diorama. Geometry is expressed in island units (x,z,height). */
(() => {
'use strict';
const c=document.getElementById('island'), g=c.getContext('2d');
const TAU=Math.PI*2, PI=Math.PI, sin=Math.sin,cos=Math.cos;
const colors=['#ed9067','#90c794','#8ebfe5','#e7bb61','#c7a2d7','#77cfc4'];
const tints=['#f7dbca','#d1e8cb','#d7e8f4','#f8e9bd','#e8d9ee','#cbece4'];
window.IsleColors=tints;
if(!g){c.replaceWith(document.createTextNode('Graphics are unavailable. The crew list and activity log still work below.'));return;}
const reduced=matchMedia('(prefers-reduced-motion: reduce)'), idle=[[ -4.8,-1.23],[-3.1,-1.65],[-1.4,-1.34],[-4.88,.38],[-3.09,.22],[-1.40,.43]], desks=[[1.03,-.55],[2.95,-.55],[4.89,-.55],[1.03,1.65],[2.95,1.65],[4.89,1.65]], manager=[2.35,-3.36], gate=[-.54,-.07], ladder=[-.48,-.07];
let scale=1, W=1,H=1, cx=0,cy=0,angle=.56,zoom=1,ca,sa;
const elevation=.55, rise=.84,clamp=(a,l,h)=>Math.min(h,Math.max(l,a));
let slots=Array.from({length:6},(_,i)=>({slot:i+1,status:'idle'})), initialized=false, movement=[], dotRun=null, dotWorking=false;
let hit=[],calls=[],lastFrame=-1,invalid=true,time=0,stamp=0;
function P(x,z,y=0){let d=x*sa+z*ca;return [cx+(x*ca-z*sa)*scale,cy+(d*elevation-y*rise)*scale]}
function path(p,fill,stroke,lw=.022){if(!p.length)return;g.beginPath();g.moveTo(...p[0]);for(let i=1;i<p.length;i++)g.lineTo(...p[i]);g.closePath();if(fill){g.fillStyle=fill;g.fill()}if(stroke){g.strokeStyle=stroke;g.lineWidth=Math.max(.5,lw*scale);g.stroke()}}
function poly(points,fill,stroke,lw){path(points.map(q=>P(...q)),fill,stroke,lw)}
function line(pts,col='white',w=.032){if(!pts.length)return;g.beginPath();g.moveTo(...P(...pts[0]));pts.slice(1).forEach(p=>g.lineTo(...P(...p)));g.lineWidth=Math.max(.55,w*scale);g.lineCap='round';g.lineJoin='round';g.strokeStyle=col;g.stroke()}
function ovalScreen(x,y,rx,ry,col,stroke,lw=1){g.beginPath();g.ellipse(x,y,Math.max(.1,rx),Math.max(.1,ry),0,0,TAU);if(col){g.fillStyle=col;g.fill()}if(stroke){g.strokeStyle=stroke;g.lineWidth=lw;g.stroke()}}
function ellipse(x,z,y,rx,rz,fill,stroke=null,lw=.025){let pts=[];for(let j=0;j<32;j++){const a=j*TAU/32;pts.push([x+rx*cos(a),z+rz*sin(a),y])}poly(pts,fill,stroke,lw)}
function rect(x,z,w,d,y,color){poly([[x-w/2,z-d/2,y],[x+w/2,z-d/2,y],[x+w/2,z+d/2,y],[x-w/2,z+d/2,y]],color)}
function hull(x,z,w,d,b=.12){const a=w/2,k=d/2;return [[-a+b,-k],[a-b,-k],[a,-k+b],[a,k-b],[a-b,k],[-a+b,k],[-a,k-b],[-a,-k+b]].map(p=>[p[0]+x,p[1]+z])}
function prism(hull,y0,y1,top,side,shade){for(let i=0;i<hull.length;i++){let a=hull[i],b=hull[(i+1)%hull.length],vx=b[0]-a[0],vz=b[1]-a[1];if(vz*sa-vx*ca <=.00001)continue;poly([[...a,y0],[...b,y0],[...b,y1],[...a,y1]],Math.abs(vx)>Math.abs(vz)?side:shade)}poly(hull.map(q=>[...q,y1]),top)}
function box(x,z,y,w,d,h,top,side,shade=side,bevel=.016){prism(hull(x,z,w,d,Math.min(bevel,w/3,d/3)),y,y+h,top,side,shade)}
function item(x,z,f){calls.push([x*sa+z*ca,f])}
function ball(x,z,y,r,light,dark,flat=1){const p=P(x,z,y);let R=r*scale;const gr=g.createRadialGradient(p[0]-R*.35,p[1]-R*.4,.3,p[0],p[1],R*1.1);gr.addColorStop(0,light);gr.addColorStop(1,dark);ovalScreen(...p,R,R*flat,gr)}
function label(x,z,y,s,bg,fg='#fffef3',sz=.19){const p=P(x,z,y);g.font='bold '+Math.max(8,sz*scale)+'px ui-monospace, monospace';const aw=g.measureText(s).width,h=Math.max(11,.31*scale),w=aw+h*.65;g.beginPath();g.roundRect(p[0]-w/2,p[1]-h/2,w,h,Math.min(4,h*.3));g.fillStyle=bg;g.fill();g.textAlign='center';g.textBaseline='middle';g.fillStyle=fg;g.fillText(s,p[0],p[1]+.5)}
function shadow(x,z,rx,rz,y=.04){ellipse(x+.10,z+.08,y,rx,rz,'#384f3a25')}
function palm(x,z,h,seed){item(x,z,()=>{let root=[x,z,.02], tip=[x+.22*cos(seed),z+.22*sin(seed),h];shadow(x,z,.58,.34);for(let i=0;i<7;i++){let t0=i/7,t1=(i+1)/7;let b=[root[0]+(tip[0]-root[0])*t0*t0,root[1]+(tip[1]-root[1])*t0*t0,t0*h],a=[root[0]+(tip[0]-root[0])*t1*t1,root[1]+(tip[1]-root[1])*t1*t1,t1*h];line([b,a],i%2?'#b88851':'#c39b60',.16-.04*t0)}
let leaves=[];for(let j=0;j<8;j++){let a=j*TAU/8+seed,dx=cos(a),dz=sin(a),l=h*(.44+.046*(j%3));leaves.push([dx*sa+dz*ca,()=>{const p=(t,v,dy)=>[tip[0]+dx*l*t-dz*v,tip[1]+dz*l*t+dx*v,h+dy];const tip2=p(1,0,-.22*h),mid=p(.48,0,.10*h),left=p(.51,.19*h/2,.07*h),right=p(.50,-.16*h/2,.055*h);poly([tip,mid,tip2,left],['#54ae69','#409b62','#63bd78'][j%3]);poly([tip,right,tip2,mid],['#258260','#247c5e','#36965f'][j%3]);line([tip,mid,tip2],'#85bf70',.018)}])}leaves.sort((a,b)=>a[0]-b[0]).forEach(x=>x[1]());ball(...tip,.09,'#e8c780','#b19059')})}
function shrub(x,z,n=0){item(x,z,()=>{shadow(x,z,.25,.19);ball(x-.12,z,.15,.24,'#9ccb75','#549a67',.75);ball(x+.14,z+.04,.13,.19,'#a7d578','#67a267',.79);if(n){ball(x,z,.29,.08,'#ffd982','#f6a24b')}})}
function desk(x,z,i,wide=false){item(x,z,()=>{const w=wide?2.28:1.28;shadow(x,z,w*.56,.47,.12);for(const a of [-1,1])for(const b of [-1,1])box(x+a*w*.4,z+b*.22,.13,.075,.09,.44,'#c2915d','#ac8057','#987250');box(x,z,.55,w,.69,.11,wide?'#cb8553':'#eabf83','#b18055','#ac7851',.055);
const m=.79;box(x,z-.1,.66,.09,.12,.11,'#52675f','#455a51');box(x,z-.14,m,wide?.93:.62,.095,.37,'#49665e','#314e48','#36564e',.035);
const xx=wide?.42:.27,zz=z-.085,active=wide?dotWorking:slots[i]?.status==='working';poly([[x-xx,zz,m+.035],[x+xx,zz,m+.035],[x+xx,zz,m+.335],[x-xx,zz,m+.335]],active?'#88dac2':'#6c958c');
for(let n=0;n<(active?3:1);n++){line([[x-xx*.70,zz+.002,m+.26-n*.06],[x+xx*(n===1?.65:.1),zz+.002,m+.26-n*.06]],active?'#e6ffd9':'#aac6ad',.014)}
box(x-.01,z+.16,.66,.44,.17,.025,'#7d8f79','#697a6b');if(wide){box(x+.74,z+.05,.66,.17,.18,.14,'#ffe5a1','#dd9261','#c48958');label(x,z-.22,1.44,'DOT','#1c5146','#dcf28e',.20)}else{label(x+.48,z+.20,.78,String(i+1),'#f8e8c8','#725637',.15)}})}
function parasol(x,z){item(x,z,()=>{shadow(x,z,.54,.39);line([[x,z,.03],[x,z,1.47]],'#927455',.07);let fs=[];for(let i=0;i<10;i++){let a=i*TAU/10,b=(i+1)*TAU/10;fs.push([sin((a+b)/2+angle),()=>{poly([[x,z,1.64],[x+.75*cos(a),z+.75*sin(a),1.29],[x+.75*cos(b),z+.75*sin(b),1.29]],i%2?'#ffdcac':'#f48d67')}])}fs.sort((a,b)=>a[0]-b[0]).forEach(v=>v[1]());ball(x,z,1.65,.055,'#fff3cd','#deaa71')})}
function ladderAt(x,z,carried=false){let yy=carried?.48:.08,offset=carried?.16:0;for(let s of [-.16,.16]){line([[x-.28,z+s,yy-.08],[x-.07,z+s,yy+.28],[x+.07,z+s,yy+.52],[x+.20,z+s,yy+.51],[x+.25,z+s,yy+.36]],'#f0d38e',.06);line([[x+.13,z+s,yy+.51],[x+.20,z+s,yy+.51]],'#fff1b1',.04)}for(let j=0;j<4;j++){const a=j/4;line([[x-.25+a*.37,z-.15,yy-.03+a*.50],[x-.25+a*.37,z+.15,yy-.03+a*.50]],'#bc8050',.065)}}
function robot(x,z,b,i,swim,walk,t,selected=false){item(x,z,()=>{const isDot=i<0, s=isDot?1.25:1,k=(isDot?'#d5f077':colors[i]),phi=t*(swim?1.6:2.6)+i*1.8, bob=reduced.matches?0:(swim?.045*sin(phi):walk?.055*Math.abs(sin(t*10)):.012*sin(phi));const base=b+bob;const p=P(x,z,base);const u=scale*s;
if(swim){ellipse(x,z,base+.02,.44,.33,null,'#d7fff090',.026);ellipse(x,z,base+.03,.365,.27,k);ellipse(x,z,base+.032,.24,.17,'#66c6bc');}else{shadow(x,z,.24,.14,b+.01);const stride=walk&&!reduced.matches?.08*sin(t*10):0;for(const [sg,st] of [[-1,stride],[1,-stride]]){const pp=P(x+sg*.11,z+st,base+.075);ovalScreen(...pp,u*.09,u*.052,'#405b51')}}
const body=P(x,z,base+(swim?.19:.24)*s);ovalScreen(...body,u*.185,u*.196,k,'#5e82716b',.7);
for(let sg of [-1,1]){let ap=[body[0]+sg*u*.20,body[1]+u*(swim?-.016:.025)];ovalScreen(...ap,u*.066,u*.068,'#eee9d5','#476e5a40',.75)}
const head=P(x,z,base+(swim?.46:.56)*s),r=u*.245;const grad=g.createRadialGradient(head[0]-r*.38,head[1]-r*.42,.1,head[0],head[1],r*1.18);grad.addColorStop(0,'#fffef1');grad.addColorStop(.68,'#ecebd5');grad.addColorStop(1,'#b3c6b2');ovalScreen(...head,r,r*.90,grad,'#45645799',.9);
const blink=!reduced.matches&&(t+i*.73)%5>4.84;ovalScreen(head[0]+r*.075,head[1]+r*.11,r*.71,r*.37,'#243f36');
for(const sg of [-1,1])ovalScreen(head[0]+r*(sg*.29+.075),head[1]+r*.10,r*.102,blink?r*.03:r*.135,'#d0f9af');
let at=[head[0]+r*.11,head[1]-r*.83];g.strokeStyle='#486856';g.lineWidth=Math.max(1,u*.042);g.beginPath();g.moveTo(...at);g.lineTo(at[0]+r*.10,at[1]-r*.33);g.stroke();ovalScreen(at[0]+r*.10,at[1]-r*.37,r*.165,r*.14,k);
if(isDot){let xx=head[0]-r*.93,yy=head[1];ovalScreen(xx,yy,r*.17,r*.30,'#eab753');ovalScreen(head[0]+r*.94,yy,r*.17,r*.30,'#eab753')}
else{const pp=P(x,z,base+(swim?.93:1.04)*s);label(x,z,base+(swim?.93:1.04)*s,String(i+1),selected?'#174d42':'#365e52','#fff3cf',.155);hit.push({x:head[0],y:(head[1]+pp[1])/2,r:Math.max(u*.45,11),slot:i+1})}
})}
function pool(t){const px=-3.18,pz=-.61;prism(hull(px,pz,5.42,3.79,.25),.02,.145,'#f4e9ce','#cfbc98','#c7b392');prism(hull(px,pz,5.12,3.51,.16),.145,.157,'#348f91','#438e89','#438e89');poly(hull(px,pz+.035,4.97,3.34,.13).map(q=>[...q,.158]),'#61c4bc');
for(let i=0;i<12;i++){const x=px-2.44+i*.435;line([[x,pz-1.53,.16],[x,pz+1.57,.16]],'#4caeae',.013)}for(let j=0;j<8;j++){const z=pz-1.53+j*.43;line([[px-2.40,z,.16],[px+2.40,z,.16]],'#50afac',.013)}
for(let j=0;j<42;j++){const xx=px-2.28+((j*.618034)%1)*4.65, zz=pz-1.42+((j*.3847)%1)*2.85, drift=.04*sin(t+j);line([[xx-.06,zz+drift,.182],[xx+.08,zz+.04+drift,.182],[xx+.18,zz+.02+drift,.182]],j%3?'#95dcd0':'#c5ecda',.019)}
/* Two shallow steps catch the sun at the far end. */
for(let j=0;j<3;j++){line([[px-2.25+j*.12,pz-1.46,.17],[px-2.25+j*.12,pz+1.46,.17]],'#b9e2c7',.033)}
}
function boardwalk(){prism(hull(3.12,-.58,6.05,7.10,.27),.015,.125,'#e5cc9f','#c3ae82','#c1a982');for(let j=0;j<21;j++){let z=-3.9+j*.335;line([[.34,z,.13],[5.93,z,.13]],'#d3b98f',.018)}
for(let j=0;j<3;j++){const x=.67+j*1.95;for(let k=0;k<2;k++){box(x,2.78+k*.0,.13,.50,.03,.012,'#b6a481','#b6a481')}}}
function coast(t){const shape=[[-6.55,-3.25],[-6.14,-4.08],[-4.75,-4.47],[-2.64,-4.33],[-1.32,-4.57],[1.2,-4.49],[3.51,-4.59],[5.50,-4.24],[6.48,-3.65],[6.7,-2.21],[6.59,-.37],[6.77,1.43],[6.36,3.29],[5.28,3.97],[3.22,4.13],[1.65,4.44],[-.26,4.18],[-2.18,4.37],[-3.79,4.21],[-5.62,3.78],[-6.53,2.90],[-6.8,1.15],[-6.66,-.47],[-6.85,-1.93]];
ellipse(.40,.36,-.59,7.35,5.20,'#6dbdb133');for(let j=3;j>=1;j--){const ex=1+j*.034+.0025*sin(t*.55);poly(shape.map(([x,z])=>[x*ex,z*ex,-.43]),j%2?'#ace0d4a6':'#d6eee1ba')}
prism(shape,-.53,-.11,'#e4c492','#b78b62','#c49d6c');prism(shape,-.12,.006,'#e8cd99','#ddbb85','#d3b37b');let grass=shape.map(([x,z])=>[x*.972,z*.959]);prism(grass,.006,.04,'#a9c981','#95b779','#91b77a');
for(let n=0;n<93;n++){const x=-6.2+((n*.61803)%1)*12.1,z=-3.72+((n*.37137)%1)*7.34;if((x>-.1&&x<6.15&&z<3)||(x<-0.41&&z>-2.6&&z<1.42))continue;line([[x-.05,z,.05],[x+.035,z+.015,.05]],n%2?'#96bb79':'#c8d391',.026)}
boardwalk();pool(t);
for(let j=0;j<8;j++){const x=-5.52+j*.66,z=2.11+.21*sin(j*.59);prism(hull(x,z,.42,.23,.06),.04,.07,'#ece0bf','#cdbb97','#c9b995')}
}
function lounge(x,z){item(x,z,()=>{shadow(x,z,.41,.27);for(const end of [-.41,.41])box(x+end,z,.05,.09,.44,.12,'#c49e6a','#b6946e');box(x,z,.16,1.05,.45,.085,'#f6dfa9','#bca17d');for(let j=0;j<6;j++)rect(x-.44+j*.166,z,.078,.43,.252,'#7cbeb0');poly([[x+.28,z-.225,.25],[x+.59,z-.225,.55],[x+.59,z+.225,.55],[x+.28,z+.225,.25]],'#e4dab1');for(let j=0;j<2;j++){let u=.03+j*.135;line([[x+.28+u,z-.214,.25+u],[x+.28+u,z+.214,.25+u]],'#7cbeb0',.063)}})}
function flag(x,z,t){item(x,z,()=>{line([[x,z,.03],[x,z,1.61]],'#a78359',.07);const k=.045*sin(t*2);poly([[x,z,1.60],[x+.52,z+k,1.51],[x+.42,z+k,1.32],[x,z,1.38]],'#ef9770');ball(x,z,1.64,.05,'#f7cc82','#c18d54')})}
function sea(){const bg=g.createLinearGradient(0,0,W,H);bg.addColorStop(0,'#d6ede3');bg.addColorStop(.68,'#b5ded7');bg.addColorStop(1,'#a8d6cf');g.fillStyle=bg;g.fillRect(0,0,W,H);for(let k=0;k<100;k++){const x=(k*.61803%1)*W,y=(k*.38141%1)*H,lg=3+(k%6)*1.6;g.strokeStyle=k%3?'#83bcb534':'#f4f9e877';g.lineWidth=1;g.beginPath();g.moveTo(x-lg,y);g.quadraticCurveTo(x,y+2,x+lg,y);g.stroke()}}
function travel(points,t){const lens=[];let total=0;for(let j=1;j<points.length;j++){const a=points[j-1],b=points[j];const len=Math.hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2]);lens.push(len);total+=len}let d=clamp(t,0,1)*total;for(let i=0;i<lens.length;i++){if(d<=lens[i]||i===lens.length-1){const a=points[i],b=points[i+1],v=lens[i]?clamp(d/lens[i],0,1):0;return a.map((p,j)=>p+(b[j]-p)*v)}d-=lens[i]}}
function seat(i){return [desks[i][0]-.21,desks[i][1]+.59,.135]}
function water(i,t){const a=idle[i];return [a[0]+.105*sin(t*.49+i),a[1]+.085*cos(t*.55+i),.172]}
function pose(i,t){const m=movement[i];if(m){let p=(performance.now()-m.start)/m.duration;if(reduced.matches||p>=1)movement[i]=null;else{const q=travel(m.points,p);return [q,q[0]<-.81,true]}}return slots[i]?.status==='working'?[seat(i),false,false]:[water(i,t),true,false]}
function setState(next,coordinator,opt={}){const now=performance.now(), prev=slots;let launched=false;
for(let i=0;i<6;i++){const was=prev[i]?.status==='working',will=next[i]?.status==='working';if(!initialized||opt.instant||reduced.matches){movement[i]=null;continue}if(was!==will){const q=pose(i,time)[0],fwd=[q,[-.95,-.07,.17],[-.50,-.07,.26],[-.21,-.07,.08],[.02,desks[i][1]+.69,.12],seat(i)],back=[q,[.02,desks[i][1]+.69,.12],[-.21,-.07,.08],[-.50,-.07,.26],[-.95,-.07,.17],water(i,time)];movement[i]={points:will?fwd:back,start:now+(will?700:0),duration:will?4400:3750};if(will)launched=true}}
if(launched)dotRun={start:now};if(opt.instant)dotRun=null;slots=next;dotWorking=coordinator==='working';initialized=true;invalid=true}
function draw(ms){if(!invalid&&ms-lastFrame<50)return;lastFrame=ms;invalid=false;time=reduced.matches?0:ms/1000;ca=cos(angle);sa=sin(angle);const rect=c.getBoundingClientRect();W=Math.max(1,rect.width);H=Math.max(1,rect.height);let dpr=Math.min(devicePixelRatio||1,2);if(c.width!==Math.round(W*dpr)||c.height!==Math.round(H*dpr)){c.width=Math.round(W*dpr);c.height=Math.round(H*dpr)}g.setTransform(dpr,0,0,dpr,0,0);
const ground=[[-6.8,-4.4],[-6.8,4.4],[6.8,-4.4],[6.8,4.4]],ls=ground.map(([x,z])=>x*ca-z*sa),vs=ground.map(([x,z])=>(x*sa+z*ca)*elevation),extra=[[-5.9,-3.1,2.76],[5.7,3.4,1.52],[.7,-3.83,2.1],[-6,2.2,1.85]].map(([x,z,y])=>(x*sa+z*ca)*elevation-y*rise);const a=Math.min(...vs,...extra),b=Math.max(...vs)+.5;scale=Math.min((W-(W<500?13:40))/(Math.max(...ls)-Math.min(...ls)),(H-(H<310?49:57))/(b-a))*zoom;cx=W/2;cy=H/2-(b+a)/2*scale+(H<310?0:3);sea();calls=[];hit=[];coast(time);palm(-5.85,-3.16,2.58,.3);palm(-5.0,-3.72,1.87,.9);palm(-6.01,2.28,1.90,1.4);palm(.45,-3.75,1.92,.1);palm(5.75,3.19,1.49,.74);
[[-5.92,-2.85],[-5.52,-3.66],[-4.1,-3.80],[-5.94,2.74],[-4.63,3.36],[-2.76,3.77],[-1.23,-3.8],[.6,-3.7],[4.9,3.44],[5.46,3.12],[6.25,.96],[6.01,-2.99]].forEach(([x,z],i)=>shrub(x,z,i%3===0));lounge(-4.70,1.85);parasol(-5.42,1.54);flag(-2.25,3.38,time);
for(let i=0;i<6;i++)desk(...desks[i],i);desk(3.31,-2.85,-1,true);
let dt=dotRun?(ms-dotRun.start)/1000:999, dm=[...manager,.24], carrying=false;
if(dt<4.2&&!reduced.matches){const route=[[...manager,.24],[1.0,-2.64,.13],[-.2,-.39,.08],[-.2,-.39,.08],[1,-2.64,.13],[...manager,.24]];dm=travel(route,dt/4.2);carrying=dt<2.05;}else dotRun=null;
if(carrying)item(dm[0]+.2,dm[1],()=>ladderAt(dm[0]+.22,dm[1],true));
else if(slots.some(x=>x.status==='working')||movement.some(Boolean))item(...ladder,()=>ladderAt(...ladder));else item(2.18,-3.11,()=>ladderAt(2.18,-3.11));
robot(...dm,-1,false,!!dotRun,time);for(let j=0;j<6;j++){const [q,sw,walk]=pose(j,time);robot(...q,j,sw,walk,time)}
calls.sort((a,b)=>a[0]-b[0]);calls.forEach(f=>f[1]());document.getElementById('needle').style.transform='rotate('+(-angle*180/PI)+'deg)'}
function loop(ms){if(!document.hidden&&(!reduced.matches||invalid))draw(ms);requestAnimationFrame(loop)}requestAnimationFrame(loop);
new ResizeObserver(()=>invalid=true).observe(c);reduced.addEventListener('change',()=>invalid=true);
function adj(a,z=1,home=false){if(home){angle=.56;zoom=1}else{angle+=a;zoom=clamp(zoom*z,.70,1.80)}invalid=true}
document.getElementById('turn').onclick=()=>adj(PI/6);document.getElementById('minus').onclick=()=>adj(0,.88);document.getElementById('plus').onclick=()=>adj(0,1.13);document.getElementById('home').onclick=()=>adj(0,1,true);
c.addEventListener('wheel',e=>{if(Math.abs(e.deltaY)>0){e.preventDefault();adj(0,Math.exp(-e.deltaY*.0012))}},{passive:false});
let drag=null;c.addEventListener('pointerdown',e=>{if(e.button!==0)return;drag={x:e.clientX,y:e.clientY,a:angle,moved:false};c.setPointerCapture(e.pointerId)});c.addEventListener('pointermove',e=>{if(!drag)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>6)drag.moved=true;if(drag.moved){angle=drag.a+dx*.009;invalid=true}});c.addEventListener('pointerup',e=>{if(drag&&!drag.moved){const r=c.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;const a=hit.slice().reverse().find(p=>Math.hypot(p.x-x,p.y-y)<p.r);if(a)window.IsleUI?.select(a.slot)}drag=null});c.addEventListener('pointercancel',()=>drag=null);
c.addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','+','=','-','0','Home'].includes(e.key)){e.preventDefault();if(e.key==='ArrowLeft')adj(-.16);else if(e.key==='ArrowRight')adj(.16);else if(e.key==='-')adj(0,.89);else if(e.key==='Home'||e.key==='0')adj(0,1,true);else adj(0,1.12)}});
window.IsleScene={setState};
})();
