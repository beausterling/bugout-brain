const json=(msg,status=200)=>Response.json(msg,{status,headers:{'Cache-Control':'no-store'}});
async function hash(token){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(token))),n=>n.toString(16).padStart(2,'0')).join('')}
export default {async fetch(req,env){
 const u=new URL(req.url),path=u.pathname;
 if(req.method==='GET'||req.method==='HEAD'){
 if(path==='/')return new Response(req.method==='GET'?page:null,{headers:{'Content-Type':'text/html;charset=utf-8','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; form-action 'self'"}})
 if(path==='/kit.js')return new Response(req.method==='GET'?modelScript:null,{headers:{'Content-Type':'text/javascript;charset=utf-8','Cache-Control':'public,max-age=300'}})
 if(Object.hasOwn(files,path))return new Response(req.method==='GET'?Uint8Array.from(atob(files[path]),c=>c.charCodeAt(0)):null,{headers:{'Content-Type':path.endsWith('pdf')?'application/pdf':path.endsWith('webp')?'image/webp':'image/png','Cache-Control':'public,max-age=3600'}})
 return new Response('Not found',{status:404})
 }
 if(req.method!=='POST'||!['/join','/remove'].includes(path))return json({},405)
 if(req.headers.get('sec-fetch-site')==='cross-site'||req.headers.get('content-type')!=='application/json')return json({},403)
 if(+req.headers.get('content-length')>2048)return json({},413)
 const data=await req.json().catch(()=>null);
 if(!data)return json({},400)
 try{
 if(path==='/remove'){
 if(!/^[0-9a-f-]{36}$/.test(data.code))return json({},400);
 let r=await env.DB.prepare('DELETE FROM launch_interest WHERE removal_hash = ?').bind(await hash(data.code)).run()
 return json({removed:!!r.meta.changes})
 }
 let email=typeof data.email==='string'?data.email.trim().toLowerCase():'';
 if(data.website||data.consent!==true||email.length>254||!/^[a-z0-9][a-z0-9._%+'-]*@[a-z0-9.-]+\.[a-z]{2,}$/i.test(email)||!['ready','details','price'].includes(data.preference))return json({},400);
 const code=crypto.randomUUID(),source=['instagram','youtube','reddit','direct','x'].includes(data.source)?data.source:'direct';
 const r=await env.DB.prepare('INSERT INTO launch_interest(email,preference,source,removal_hash) VALUES (?,?,?,?) ON CONFLICT(email) DO NOTHING').bind(email,data.preference,source,await hash(code)).run()
 return json({ok:true,code:r.meta.changes?code:null})
 }catch{return json({},503)}
}}
