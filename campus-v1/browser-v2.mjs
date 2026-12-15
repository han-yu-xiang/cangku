import {chromium} from 'playwright';
import {spawn} from 'node:child_process';
import {mkdir,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const server=spawn(process.execPath,['server.mjs'],{stdio:'inherit'});let browser;
const report={version:'2.0.0',errors:[],consoleErrors:[],frames:[]};
await mkdir('validation-v2',{recursive:true});
try{
  for(let i=0;i<60;i++){try{if((await fetch('http://127.0.0.1:8765/')).ok)break;}catch{}await new Promise(r=>setTimeout(r,200));}
  browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
  const page=await browser.newPage({viewport:{width:1000,height:650},deviceScaleFactor:1});
  page.on('pageerror',e=>report.errors.push(e.message));page.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load resource/.test(m.text()))report.consoleErrors.push(m.text().slice(0,1800));});
  await page.goto('http://127.0.0.1:8765/?validation',{waitUntil:'domcontentloaded',timeout:90000});
  await page.waitForFunction(()=>typeof window.campusValidationFrame==='function',{},{timeout:180000});
  report.diagnostics=await page.evaluate(()=>window.campusDiagnostics);
  assert.equal(report.diagnostics.buildings,115);assert.equal(report.diagnostics.roads,291);assert.equal(report.diagnostics.loadedTextures,27);assert(report.diagnostics.hdrLoaded);assert(report.diagnostics.detail.profiledBuildings>=15);
  const views=[{name:'north-aerial',position:[0,230,-100],target:[0,4,-140],walk:false},{name:'north-street',position:[-32,1.85,-177],target:[30,4,-220],walk:true}];
  for(const v of views){await page.evaluate(v=>{window.campusValidationPose(v);window.campusValidationFrame(false);},v);await page.screenshot({path:'validation-v2/'+v.name+'.png',timeout:90000});report.frames.push(v.name);}
  assert.equal(report.errors.length,0);assert(!report.consoleErrors.some(x=>/shader error|VALIDATE_STATUS|WebGLProgram/i.test(x)));
  report.passed=true;
}catch(e){report.passed=false;report.failure=e.message;process.exitCode=1;}finally{await writeFile('validation-v2/browser-report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));await browser?.close();server.kill();}
