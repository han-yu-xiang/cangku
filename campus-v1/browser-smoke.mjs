import {chromium} from 'playwright';
import {spawn} from 'node:child_process';import {mkdir,writeFile} from 'node:fs/promises';
const server=spawn(process.execPath,['server.mjs'],{stdio:'inherit'});let browser;
await mkdir('validation',{recursive:true});
const report={errors:[],consoleErrors:[],status:'not started'};
try{
for(let i=0;i<50;i++){try{if((await fetch('http://127.0.0.1:8765/')).ok)break;}catch{}await new Promise(r=>setTimeout(r,200));}
browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
let page=await browser.newPage({viewport:{width:1280,height:800},deviceScaleFactor:1});
page.on('pageerror',e=>report.errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load resource/.test(m.text()))report.consoleErrors.push(m.text().slice(0,1200));});
await page.goto('http://127.0.0.1:8765/',{waitUntil:'domcontentloaded',timeout:90000});
await page.waitForFunction(()=>window.campusDiagnostics?.triangles>0,{},{timeout:180000});
await page.waitForTimeout(3500);report.diagnostics=await page.evaluate(()=>window.campusDiagnostics);report.status=await page.locator('#status').innerText();report.errorBox=await page.locator('#error').innerText();
await page.screenshot({path:'validation/birdseye.png',timeout:60000});
await page.locator('#mode').click();await page.waitForTimeout(2000);await page.screenshot({path:'validation/street.png',timeout:60000});
report.streetError=await page.locator('#error').innerText();if(report.streetError)throw Error(report.streetError);if(!report.diagnostics.materialKinds.includes('foliage')||!report.diagnostics.materialKinds.includes('metal'))throw Error('Missing new material categories');if(report.errors.length||report.consoleErrors.some(s=>/shader error|VALIDATE_STATUS|WebGLProgram/i.test(s)))throw Error('Browser or shader errors');
if(report.diagnostics.loadedTextures<12||!report.diagnostics.hdrLoaded)throw Error('Real resource loading insufficient');
report.passed=true;
}catch(e){report.passed=false;report.failure=e.message;process.exitCode=1;}finally{await writeFile('validation/browser-report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));await browser?.close();server.kill();}
