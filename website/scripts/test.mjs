import { DatabaseSync } from 'node:sqlite';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import app from '../dist/server/index.js';
const db=new DatabaseSync(':memory:');db.exec(readFileSync('drizzle/0000_launch.sql','utf8'));
const env={DB:{prepare:q=>({bind:(...args)=>({run:()=>({meta:db.prepare(q).run(...args)})})})}};
const call=(path,data)=>app.fetch(new Request('https://example.org'+path,data?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(data)}:{}),env);
for(let path of ['/kit.js','/','/kit.webp','/1.png','/2.png','/3.png','/4.png','/Bugout-Brain-C.pdf'])assert.equal((await call(path)).status,200)
const a={email:'unit@example.com',preference:'ready',consent:true,source:'instagram'};
for(let bad of [{email:'bad'},{consent:false},{website:'bot'},{preference:'bad'}])assert.equal((await call('/join',{...a,...bad})).status,400);
let {code}=await (await call('/join',a)).json();assert.ok(code);
await call('/join',a);assert.equal(db.prepare('select count(*) as n from launch_interest').get().n,1);
assert.equal((await (await call('/remove',{code})).json()).removed,true);
assert.equal(db.prepare('select count(*) as n from launch_interest').get().n,0);
assert.equal((await call('/join')).status,404);
console.log('All asset, signup, validation, duplicate and deletion tests passed')
