import {Vector3,Matrix4,Matrix3} from 'three'
// Orthographic triangle rasterizer for browsers without a WebGL2 context.
export function software(canvas){
 const ctx=canvas.getContext('2d');let w,h,image,z,pixels,ratio=1
 const cache=new WeakMap(),textures=new WeakMap()
 const key=new Vector3(-.45,.84,.32).normalize(),back=new Vector3(.36,.4,-.87).normalize()
 return {
 setPixelRatio(r){ratio=Math.min(1.4,r)},
 setSize(x,y){const factor=Math.min(ratio,Math.sqrt(510000/(x*y)));canvas.width=w=Math.round(x*factor);canvas.height=h=Math.round(y*factor);image=ctx.createImageData(w,h);pixels=image.data;z=new Float32Array(w*h)},
 render(scene,cam){
 z.fill(2);pixels.fill(0)
 const vp=new Matrix4().multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse),mat=new Matrix4(),norm=new Matrix3(),v=new Vector3(),n=new Vector3()
 scene.traverse(obj=>{
 if(!obj.isMesh)return
 const g=obj.geometry,m=obj.material,attr=g.attributes
 let store=cache.get(g)
 if(!store){
 const count=attr.position.count,idx=g.index?.array||Uint32Array.from({length:count},(_,i)=>i)
 store={idx,points:new Float32Array(3*count)};cache.set(g,store)
 }
 const {idx,points:p}=store;mat.multiplyMatrices(vp,obj.matrixWorld);norm.getNormalMatrix(obj.matrixWorld)
 for(let i=0;i<attr.position.count;i++){
 v.fromBufferAttribute(attr.position,i).applyMatrix4(mat)
 p[i*3]=(v.x+1)*w*.5;p[i*3+1]=(1-v.y)*h*.5;p[i*3+2]=v.z
 }
 let tex=null,tw=0,th=0
 if(m.map){
 let img=m.map.image;tw=img.width;th=img.height;tex=textures.get(img)
 if(!tex){tex=img.getContext('2d').getImageData(0,0,tw,th).data;textures.set(img,tex)}
 }
 const rgb=m.color.getHex(),lit=m.emissiveIntensity||0
 for(let f=0;f<idx.length;f+=3){
 let a=idx[f]*3,b=idx[f+1]*3,c=idx[f+2]*3
 let x=p[a],y=p[a+1],bx=p[b]-x,by=p[b+1]-y,cx=p[c]-x,cy=p[c+1]-y,det=bx*cy-by*cx
 if(det>=-.004)continue
 let x0=Math.max(0,Math.floor(Math.min(x,p[b],p[c]))),x1=Math.min(w-1,Math.ceil(Math.max(x,p[b],p[c]))),y0=Math.max(0,Math.floor(Math.min(y,p[b+1],p[c+1]))),y1=Math.min(h-1,Math.ceil(Math.max(y,p[b+1],p[c+1])))
 if(x1<x0||y1<y0)continue
 n.fromBufferAttribute(attr.normal,idx[f]).applyNormalMatrix(norm)
 let lum=.57+.59*Math.max(0,key.dot(n))+.35*Math.max(0,back.dot(n))
 let red=(rgb>>16)*lum+lit*289,green=(rgb>>8&255)*lum+lit*98,blue=(rgb&255)*lum+lit*24
 let ux=0,uy=0,ub=0,uc=0,vb=0,vc=0
 if(tex){let uv=attr.uv;ux=uv.getX(idx[f]);uy=uv.getY(idx[f]);ub=uv.getX(idx[f+1])-ux;uc=uv.getX(idx[f+2])-ux;vb=uv.getY(idx[f+1])-uy;vc=uv.getY(idx[f+2])-uy}
 let dz1=p[b+2]-p[a+2],dz2=p[c+2]-p[a+2],du=cy/det,dv=-by/det
 for(let j=y0;j<=y1;j++){
 let u=(x0+.5-x)*du-(j+.5-y)*cx/det,vv=(x0+.5-x)*dv+(j+.5-y)*bx/det
 for(let i=x0;i<=x1;i++,u+=du,vv+=dv){
 if(u<-.00001||vv<-.00001||u+vv>1.00001)continue
 let index=j*w+i,d=p[a+2]+dz1*u+dz2*vv
 if(d>=z[index])continue
 let o=index*4
 if(tex){
 let xx=Math.min(tw-1,Math.max(0,((ux+ub*u+uc*vv)*tw)|0)),yy=Math.min(th-1,Math.max(0,((1-uy-vb*u-vc*vv)*th)|0)),l=(yy*tw+xx)*4
 if(tex[l+3]<12)continue
 pixels[o]=tex[l];pixels[o+1]=tex[l+1];pixels[o+2]=tex[l+2];pixels[o+3]=tex[l+3]*m.opacity
 }else{pixels[o]=red;pixels[o+1]=green;pixels[o+2]=blue;pixels[o+3]=255}
 z[index]=d
 }
 }
 }
 })
 ctx.putImageData(image,0,0)
 }}
}
