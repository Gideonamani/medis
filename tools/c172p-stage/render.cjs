const {chromium}=require('playwright-core')
;(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage']})
try{
 const p=await b.newPage({viewport:{width:960,height:600}});p.on('pageerror',console.error);await p.goto('http://127.0.0.1:8745/');await p.waitForFunction(()=>window.render)
 for(let [name,file,v,scale,at,clip,t] of JSON.parse(process.argv[2])){
 const info=await p.evaluate(a=>window.render(...a),[file+'.glb',v,scale,at,clip,t])
 console.log(name,JSON.stringify(info));await p.screenshot({path:'qa/'+name+'.png'})
 }
}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1})
