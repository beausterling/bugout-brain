import {readFileSync as read,writeFileSync as write} from "node:fs";
let files={};for(let k of ['kit.webp','1.png','2.png','3.png','4.png','Bugout-Brain-C.pdf'])files['/'+k]=read('assets/'+k).toString('base64');
write('dist/server/index.js','const files='+JSON.stringify(files)+';\nconst page='+JSON.stringify(read('worker/page.html','utf8').replace('<!--EXPLORER-->',read('worker/explorer.html','utf8')))+';const modelScript='+JSON.stringify('/*'+read('node_modules/three/LICENSE','utf8')+'*/\n'+read('dist/kit.tmp','utf8'))+';\n'+read('worker/index.js','utf8'))
