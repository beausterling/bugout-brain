import app from '../dist/server/index.js'
import {createServer} from 'node:http'
const port=process.argv.includes('--port')?+process.argv[process.argv.indexOf('--port')+1]:Number(process.env.PORT||5173)
createServer(async(req,res)=>{const r=await app.fetch(new Request('http://localhost'+req.url,{method:req.method}),{});res.writeHead(r.status,Object.fromEntries(r.headers));res.end(Buffer.from(await r.arrayBuffer()))}).listen(port,'0.0.0.0')
