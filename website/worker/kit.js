import {software} from './software.js'
import * as T from 'three'
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
const $=id=>document.getElementById(id),stage=$('stage'),canvas=$('model'),pi=Math.PI,clamp=T.MathUtils.clamp,V=T.Vector3
const parts=[
['Case','Apache 4800','The proposed 516 × 394 mm shell holds the kit in fitted foam. The lid protects the printed guide. Open the case and lift the computer out before use.',16,25],
['Laptop','Latitude 5320','A refurbished 13.3-inch Dell with 16 GB RAM, 512 GB storage and a built-in trackpad. We’re targeting a touchscreen for offline maps and guides.',55,71],
['Battery','74 Wh power bank','The battery stores solar energy for later. We’re looking for a USB-C model with enough output to charge the laptop. Runtime testing is still ahead.',32,42],
['Charger','65 W wall charger','A compact USB-C adapter for topping up at home. The dedicated foam pocket keeps its prongs away from the laptop.',33,54],
['Cables','Two USB-C leads','One lead for the solar panel and power bank, another for the laptop. Each gets its own slot so you can spot a missing cable at a glance.',15,58],
['Guide','Printed field guide','An A5 quick-start booklet with the startup sequence, charging instructions and troubleshooting steps. Read it even when the battery is empty.',31,17],
['Solar','30 W folding panel','Three sections unfold to roughly 623 × 308 mm. Place the panel in sunlight and the battery in shade. Actual output depends on conditions.',80,26],
['Sleeve','Removable sleeve','A fabric sleeve with two quick-release straps carries the folded panel outside the case. Remove it before opening the lid.',16,84]]
let chosen=-1,hot=-1,api,mode=0
const pins=[],chips=[]
function select(i){
 chosen=i;hover(-1)
 $('number3').textContent=i<0?'Kit overview':'Component 0'+(i+1)+' / 08'
 $('name3').textContent=i<0?'Explore the components':parts[i][1]
 $('copy3').textContent=i<0?'Select a numbered point or choose a component below. Switch to the exploded view to open the laptop and unfold the solar panel.':parts[i][2]
 for(let j=0;j<8;j++)for(const b of [pins[j],chips[j]])b.setAttribute('aria-pressed',j===i)
 api?.focus(i)
}
function hover(i){if(hot!==i){hot=i;chips.forEach((b,j)=>b.classList.toggle('over',j===i));api?.draw()}}
parts.forEach(([name,title],i)=>{
 for(const pin of [true,false]){
 let b=document.createElement('button');b.textContent=pin?i+1:(i+1)+' '+name;b.title=title;b.setAttribute('aria-pressed','false')
 if(pin){b.className='pin';b.hidden=true;b.setAttribute('aria-label','Inspect '+title);stage.append(b);pins.push(b)}else{$('chips').append(b);chips.push(b)}
 b.onclick=()=>select(i);b.onpointerenter=e=>{if(e.pointerType==='mouse')hover(i)};b.onpointerleave=()=>hover(-1)
 }
})
$('forward3').onclick=()=>select((chosen+1)%8);$('back3').onclick=()=>select(chosen<0?7:(chosen+7)%8)
function layout(m){mode=m;$('packed').setAttribute('aria-pressed',!m);$('spread').setAttribute('aria-pressed',!!m);api?.reset();select(-1)}
$('packed').onclick=()=>layout(0);$('spread').onclick=()=>layout(1);$('reset3').onclick=()=>layout(0)
function simple(){
 stage.classList.add('photo');canvas.hidden=true;$('fallback').hidden=false
 $('copy3').textContent='Choose a numbered point to explore the kit in this photo.'
 new ResizeObserver(()=>{let w=stage.clientWidth,h=stage.clientHeight,r=Math.min(w/1.5,h);pins.forEach((p,i)=>{p.hidden=false;p.style.left=(w/2+(parts[i][3]-50)*r*.015)+'px';p.style.top=(h/2+(parts[i][4]-50)*r*.01)+'px'})}).observe(stage)
}
function start(){
 const context=canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'});const render=context?new T.WebGLRenderer({canvas,context,alpha:true,antialias:true}):software(canvas),scene=new T.Scene(),cam=new T.OrthographicCamera(-600,600,400,-400,1,5500)
 const group=(parent,x=0,y=0,z=0)=>{let o=new T.Group();parent.add(o);o.position.set(x,y,z);return o}
 const roots=parts.map(()=>group(scene)),[shell,pc,bat,plug,cord,book,sun,bag]=roots
 const ray=new T.Raycaster(),pick=[],mats=roots.map(()=>new Set()),targets=[],models=new Map()
 const graphite=0x282e30,soft=0x393e40,rubber=0x13181a,silver=0xa1a6aa,orange=0xff6016,foam=0x424548
 const hemi=new T.HemisphereLight(0xfffaf2,0xa7afb9,1.9);scene.add(hemi)
 for(const [x,y,z,i] of [[-400,800,400,2.2],[300,300,-600,1.5]]){const light=new T.DirectionalLight(0xfff8e9,i);light.position.set(x,y,z);scene.add(light)}
 function mesh(g,geo,c,x,y,z){
 let p=g;while(p.parent!==scene)p=p.parent
 const k=roots.indexOf(p),key=k+':'+c
 let mat=models.get(key)
 if(!mat||typeof c==='object'){mat=typeof c==='object'?c:new T.MeshStandardMaterial({color:c,roughness:.64,metalness:c===silver?.42:.06});models.set(key,mat)}
 let m=new T.Mesh(geo,mat);g.add(m);m.position.set(x,y,z);m.userData.idx=k;pick.push(m);mats[k].add(mat);return m
 }
 const shapes=new Map()
 function box(g,c,x,y,z,w,h,d,r=0){const key=[w,h,d,r].join();if(!shapes.has(key))shapes.set(key,r?new RoundedBoxGeometry(w,h,d,1,r):new T.BoxGeometry(w,h,d));return mesh(g,shapes.get(key),c,x,y,z)}
 function texture(w,h,fn){const c=document.createElement('canvas');c.width=w;c.height=h;fn(c.getContext('2d'),w,h);let t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;return t}
 function decal(g,x,y,z,w,h,t,top=false){let m=mesh(g,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:t,transparent:true,side:T.DoubleSide}),x,y,z);if(top)m.rotation.x=-pi/2;return m}
 const label=(s,col='#faf5e8')=>texture(512,96,c=>{c.font='bold 68px Arial';c.fillStyle=col;c.textAlign='center';c.fillText(s,256,72,500)})
 const badge=label('BUGOUT BRAIN')
 // Shell, rubber lip, hinge, rim, and folded handle
 box(shell,graphite,0,59,0,516,118,377,16)
 box(shell,rubber,0,116,0,513,11,371,5)
 box(shell,foam,0,122,0,454,9,327,4)
 for(let side of [-1,1]){
 box(shell,soft,side*242,123,0,24,12,348,4)
 box(shell,soft,0,123,side*173,487,12,16,4)
 for(let x of [93,169,218])box(shell,graphite,side*x,60,0,12,110,387,4)
 box(shell,rubber,side*154,94,194,52,64,14,5);box(shell,soft,side*154,95,201,39,44,9,4);box(shell,orange,side*154,80,207,34,8,5,2)
 box(shell,rubber,side*71,50,202,19,26,43,6)
 box(shell,soft,side*135,128,-184,88,22,22,7)
 }
 box(shell,rubber,0,50,223,158,23,23,6);decal(shell,0,96,196,107,19,badge)
 const lid=group(shell,0,123,-180);lid.rotation.x=-.22
 box(lid,graphite,0,183,-21,513,374,47,13);box(lid,rubber,0,184,4,487,345,9,4)
 const padTex=texture(960,640,(c,w,h)=>{c.fillStyle='#26272a';c.fillRect(0,0,w,h);for(let y=0;y<h+34;y+=32)for(let x=0;x<w+34;x+=32){let a=x+y%64/2,b=y;let r=c.createRadialGradient(a-4,b-6,0,a,b,19);r.addColorStop(0,'#4a4b4c');r.addColorStop(1,'#242526');c.fillStyle=r;c.fillRect(a-16,b-16,32,32)}})
 decal(lid,0,184,9,467,328,padTex);for(let x of [-157,157])box(lid,soft,x,367,-18,64,14,51,5)
 for(let [x,z,w,d] of [[-51,-35,312,214],[163,-61,80,165],[163,88,80,80],[-133,115,148,57],[31,115,148,57]])box(shell,rubber,x,127,z,w,3,d,2)
 box(shell,orange,-49,130,78,38,4,16,2)
 // Laptop, display hinge and keyboard
 box(pc,silver,0,6,0,305.7,12,207.5,5)
 const keys=texture(1100,450,(c,w,h)=>{c.fillStyle='#777d7e';c.fillRect(0,0,w,h);let rows=['ESC  F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 DEL','~ 1 2 3 4 5 6 7 8 9 0 - + BACK','TAB Q W E R T Y U I O P [ ]','CAPS A S D F G H J K L : ENTER','SHIFT Z X C V B N M , . / SHIFT','CTRL FN ALT SPACE ALT CTRL ◀ ▲ ▼ ▶'];rows.forEach((r,i)=>{let arr=r.split(/ +/),ws=arr.map(k=>k==='SPACE'?5:k.length>3?1.6:1),u=w/ws.reduce((a,b)=>a+b),x=0;arr.forEach((k,j)=>{let ww=u*ws[j];c.beginPath();c.roundRect(x+3,75*i+3,ww-6,68,7);c.fillStyle='#1c2021';c.fill();c.font='19px Arial';c.textAlign='center';c.fillStyle='white';c.fillText(k==='SPACE'?'':k,x+ww/2,i*75+43);x+=ww})})})
 decal(pc,0,12.12,-29,281,115,keys,true);box(pc,soft,0,12,65,116,1,68,1);box(pc,silver,0,12.5,65,114,1,66,1)
 const display=group(pc,0,14.6,-102)
 box(display,silver,0,103,0,305.7,207,5,2);box(display,rubber,0,103,2.5,301,201,1,1)
 const mapTex=texture(1024,576,(c,w,h)=>{c.fillStyle='#28362c';c.fillRect(0,0,w,h);c.strokeStyle='#647659';for(let i=0;i<82;i++){c.beginPath();for(let x=0;x<w;x+=5)c.lineTo(x,i*11-165+Math.sin(x/114+i*.05)*79+Math.cos(x/37+i*.11)*14);c.stroke()}c.fillStyle='#121b16';c.fillRect(0,0,265,h);c.fillStyle='#ff732b';c.font='bold 26px Arial';c.fillText('BUGOUT BRAIN',22,64);c.fillStyle='white';['Maps','Library','AI assistant','Notes'].forEach((s,i)=>c.fillText(s,24,156+i*75));c.strokeStyle='#fc7332';c.lineWidth=7;c.setLineDash([15,9]);c.beginPath();c.moveTo(330,560);c.bezierCurveTo(970,300,395,245,808,72);c.stroke();c.fillStyle='#ff762e';c.beginPath();c.arc(808,72,18,0,pi*2);c.fill()})
 decal(display,0,106,3.2,293.7,165.2,mapTex);decal(display,0,12,3.3,32,7,label('DELL'))
 decal(display,0,103,-2.7,60,18,label('DELL','#202529')).rotation.y=pi
 box(bat,graphite,0,15,0,70,30,155,8);for(let i=0;i<4;i++)box(bat,0xd5ffe1,i*8-12,30,-56,4,2,3,1)
 box(bat,rubber,0,16,77,13,5,2,1);decal(bat,0,30.3,18,42,12,label('74 Wh'),true)
 box(plug,graphite,0,16,0,64,32,63,7);decal(plug,0,32.3,1,50,13,label('65 W'),true)
 for(let x of [-9,9])box(plug,silver,x,17,-35,4,9,10,1)
 box(plug,rubber,0,16,31,12,5,3,1)
 for(let x of [-82,82]){
 for(let j=0;j<3;j++){let r=21-j*5;const pts=[];for(let i=0;i<32;i++){let a=2*pi*i/32;pts.push(new V(x+Math.cos(a)*r+(i<8||i>=24?37:-37),6,Math.sin(a)*r))}mesh(cord,new T.TubeGeometry(new T.CatmullRomCurve3(pts,true),50,2.6,6,true),rubber,0,0,0)}
 box(cord,soft,x,7,0,14,14,48,3)
 for(let s of [-1,1]){box(cord,graphite,x+s*41,11,s*8,24,9,10,2);box(cord,silver,x+s*56,11,s*8,9,5,8,1)}
 }
 box(book,0xe7debc,0,0,0,148,210,8,2);box(book,orange,0,0,4,148,210,2,1)
 decal(book,0,42,5.1,131,25,label('BUGOUT','#151919'));decal(book,0,10,5.1,131,25,label('BRAIN','#151919'))
 decal(book,0,-84,5.1,111,17,label('QUICK START','#151919'));box(book,rubber,0,-42,6,158,17,3,1)
 const cells=texture(420,640,(c,w,h)=>{c.fillStyle='#1c2431';c.fillRect(0,0,w,h);for(let i=0;i<420;i+=6){c.fillStyle=i%42?'#252d3b':'#48515d';c.fillRect(i,0,1,640)}for(let y=0;y<640;y+=64){c.fillStyle='#737779';c.fillRect(0,y,w,2)}})
 const wings=[]
 for(let s of [0,-1,1]){
 let pivot=group(sun,s*104,0,s*6);wings.push(pivot)
 let unit=group(pivot,s*104,154,0);box(unit,graphite,0,0,0,207,308,8,4);decal(unit,0,0,4.1,188,287,cells);decal(unit,0,0,-4.1,188,287,cells).rotation.y=pi
 for(let x of [-93,93])for(let y of [-143,143])box(unit,silver,x,y,4,6,6,2,1)
 if(s===1)decal(unit,49,-122,4.3,74,16,label('30 W'))
 }
 box(bag,soft,0,20,0,338,40,224,14);box(bag,graphite,0,39,-58,329,9,98,4)
 for(let s of [-1,1]){box(bag,0x595f40,s*114,24,0,25,48,226,4);box(bag,rubber,s*114,49,-10,33,10,42,3);box(bag,soft,s*114,54,-10,22,3,23,1)}
 decal(bag,0,44,38,140,29,badge,true)
 const rest=[[-176,0,0],[-227,129,-35],[-13,129,-61],[-13,129,88],[-227,129,115],[-55,307,-204],[265,0,-75],[265,1,119]]
 const out=[[-275,0,-80],[0,28,331],[-470,34,277],[-340,32,285],[-190,49,191],[-470,310,70],[100,20,-188],[369,30,245]]
 // Reserve space for both leaves on the unfolding panel.
 out[6][0]=337;out[6][2]=-90;out[1][0]=48;out[4]=[-256,44,204];out[3][2]=359;out[7][0]=424;out[2][0]=-490
 const anchors=[[0,223,-223],[0,25,23],[0,34,0],[0,36,0],[-61,21,0],[0,0,9],[0,174,13],[0,55,0]]
 const ambientShadow=texture(128,128,(c)=>{const grad=c.createRadialGradient(64,64,0,64,64,64);grad.addColorStop(0,'#0c170fc0');grad.addColorStop(.55,'#15201566');grad.addColorStop(1,'#15201500');c.fillStyle=grad;c.fillRect(0,0,128,128)})
 const shadows=roots.map((o,i)=>{let [w,d]=[[840,620],[445,300],[150,230],[134,115],[424,94],[247,114],[790,225],[496,318]][i];const m=new T.Mesh(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map:ambientShadow,transparent:true,depthWrite:false}));m.rotation.x=-pi/2;scene.add(m);return m})
 const points=roots.map(()=>new V()),screen=roots.map(()=>new V()),focusVec=new V(),goal=new V()
 const startYaw=.19,startPitch=.64
 let width=0,height=0,spread=0,yaw=startYaw,ty=yaw,pitch=startPitch,tp=pitch,zoom=1,tz=1,req=0,prev=0,shown=true,drag=null
 const motion=matchMedia('(prefers-reduced-motion: reduce)')
 function draw(){if(shown&&!req)req=requestAnimationFrame(frame)}
 function resize(){width=stage.clientWidth;height=stage.clientHeight;render.setPixelRatio(Math.min(devicePixelRatio,1.7));render.setSize(width,height,false);if(req)cancelAnimationFrame(req);frame(performance.now())}
 const mix=(a,b,t)=>a+(b-a)*t
 function frame(ms){
 req=0;let k=motion.matches?1:1-Math.exp(-Math.min(50,ms-prev||16)/76);prev=ms
 let again=false
 function lerp(a,b,rate=k){if(Math.abs(a-b)<.001)return b;again=true;return mix(a,b,rate)}
 spread=lerp(spread,mode);yaw=lerp(yaw,ty);pitch=lerp(pitch,tp);zoom=lerp(zoom,tz)
 roots.forEach((o,i)=>{
 let a=rest[i],b=out[i];o.position.set(...a.map((v,j)=>mix(v,b[j],spread)))
 if(i>0&&i<6)o.position.y+=Math.sin(spread*pi)*(i===1?185:105)
 const sh=shadows[i];sh.position.set(o.position.x,-1,o.position.z);sh.material.opacity=i===0?.85:i===7?.65:spread*.62
 const amount=(hot>=0?hot:chosen)===i?.36:0
 mats[i].forEach(m=>{if(m.emissive){m.emissive.setHex(0xff5508);m.emissiveIntensity=lerp(m.userData.active||0,amount);m.userData.active=m.emissiveIntensity}})
 })
 display.rotation.x=mix(pi/2,-.22,spread);book.rotation.x=mix(-.22,-.37,spread)
 sun.rotation.x=-.26;wings[1].rotation.y=mix(-pi,0,spread);wings[2].rotation.y=mix(pi,0,spread)
 // Layers fold to the back of the center leaf.
 wings[1].position.z=-10;wings[2].position.z=-19
 scene.updateMatrixWorld(true)
 roots.forEach((o,i)=>points[i].fromArray(anchors[i]).applyMatrix4(o.matrixWorld))
 const front=new V(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),Math.cos(yaw)*Math.cos(pitch))
 const right=new V(Math.cos(yaw),0,-Math.sin(yaw)),up=new V().crossVectors(front,right)
 let xmin=Infinity,xmax=-Infinity,ymin=Infinity,ymax=-Infinity
 for(let i=0;i<8;i++){
 const o=roots[i],bounds=[[536,510,480],[310,20+spread*202,244],[75,42,155],[73,39,84],[300,19,57],[155,205,86],[216+spread*416,310,95],[347,55,238]][i]
 for(let x of [-.5,.5])for(let y of [0,1])for(let z of [-.5,.5]){
 const a=new V(o.position.x+x*bounds[0],o.position.y+(i===5?y-.5:y)*bounds[1],o.position.z+z*bounds[2]-(i===6||i===0?40:0))
 xmin=Math.min(xmin,a.dot(right));xmax=Math.max(xmax,a.dot(right));ymin=Math.min(ymin,a.dot(up));ymax=Math.max(ymax,a.dot(up))
 }}
 goal.copy(right).multiplyScalar((xmin+xmax)/2).addScaledVector(up,(ymin+ymax)/2)
 if(chosen>=0){const c=points[chosen].clone();if(chosen===1)c.add(new V(0,72*spread,-68*spread));if(chosen===4)c.x+=60;if(chosen===0)c.add(new V(0,-25,145));goal.lerp(new V().addScaledVector(right,c.dot(right)).addScaledVector(up,c.dot(up)),clamp((zoom-1)*1.28,0,.97))}
 if(focusVec.lengthSq()===0)focusVec.copy(goal)
 if(focusVec.distanceTo(goal)>.08){focusVec.lerp(goal,k);again=true}else focusVec.copy(goal)
 const scale=Math.min((width-36)/(xmax-xmin),(height-98)/(ymax-ymin))*zoom
 cam.left=-width/2/scale;cam.right=-cam.left;cam.top=height/2/scale;cam.bottom=-cam.top
 cam.position.copy(focusVec).addScaledVector(front,2100);cam.lookAt(focusVec);cam.updateProjectionMatrix();cam.updateMatrixWorld()
 render.render(scene,cam)
 const placed=[]
 for(let i of [chosen,...pins.map((_,i)=>i).filter(i=>i!==chosen)]){
 if(i===-1)continue
 const pos=screen[i].copy(points[i]).project(cam);let x=(pos.x+1)*width/2,y=(1-pos.y)*height/2
 if(i===1&&spread>.6)y-=23;if(i===chosen)y-=22
 let hide=x<15||x>width-15||y<54||y>height-47||!!drag
 if(!hide)for(let tries=0;tries<4&&placed.some(p=>Math.hypot(p[0]-x,p[1]-y)<29);tries++)y+=29
 if(y>height-47)hide=true
 pins[i].hidden=hide;if(!hide){placed.push([x,y]);pins[i].style.left=x+'px';pins[i].style.top=y+'px'}
 }
 if(again)draw()
 }
 function hit(e){let r=canvas.getBoundingClientRect();ray.setFromCamera({x:2*(e.clientX-r.left)/width-1,y:1-2*(e.clientY-r.top)/height},cam);return ray.intersectObjects(pick,false)[0]?.object.userData.idx??-1}
 canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,a:ty,b:tp,moved:false};canvas.setPointerCapture(e.pointerId)}
 canvas.onpointermove=e=>{if(drag){let dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.hypot(dx,dy)>5)drag.moved=true;if(drag.moved){ty=drag.a-dx*.009;tp=clamp(drag.b+dy*.006,.18,1.46);draw()}}else if(e.pointerType==='mouse'){let i=hit(e);hover(i);canvas.style.cursor=i<0?'grab':'pointer'}}
 canvas.onpointerup=e=>{if(drag&&!drag.moved)select(hit(e));drag=null;draw()}
 canvas.onpointercancel=()=>{drag=null;draw()};canvas.onpointerleave=()=>hover(-1)
 canvas.onkeydown=e=>{if(!e.key.startsWith('Arrow'))return;e.preventDefault();ty+=e.key==='ArrowLeft'?.23:e.key==='ArrowRight'?-.23:0;tp=clamp(tp+(e.key==='ArrowUp'?.13:e.key==='ArrowDown'?-.13:0),.18,1.46);draw()}
 $('plus3').onclick=()=>{tz=Math.min(tz*1.24,3.6);draw()};$('min3').onclick=()=>{tz=Math.max(tz/1.24,.8);draw()}
 api={draw,reset(){ty=startYaw;tp=startPitch;tz=1},focus(i){tz=i<0?1:[1.12,1.82,2.7,3,2.05,1.9,1.32,1.62][i];tp=i<0?startPitch:[.67,mode?.56:.94,1.02,1.05,1.12,.4,.42,.89][i];ty=i<0?startYaw:.12;draw()}}
 resize();new ResizeObserver(resize).observe(stage)
 new IntersectionObserver(([e])=>{shown=e.isIntersecting;if(shown)draw()}).observe(stage)
 canvas.addEventListener('webglcontextlost',simple,{once:true});$('fallback').hidden=true
}
const boot=new IntersectionObserver(([entry])=>{if(entry.isIntersecting){boot.disconnect();try{start()}catch(e){console.warn('Photo mode',e);simple()}}},{rootMargin:'400px'});boot.observe(stage)
