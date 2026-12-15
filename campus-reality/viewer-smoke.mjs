import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { mkdirSync, writeFileSync } from "node:fs";
const server=spawn(process.execPath,["server.mjs"],{stdio:"inherit"});
let browser;
try {
  for(let i=0;i<40;i++){try{if((await fetch("http://127.0.0.1:8766")).ok)break;}catch{} await new Promise(r=>setTimeout(r,250));}
  browser=await chromium.launch({headless:true,args:["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
  const page=await browser.newPage({viewport:{width:1000,height:700}});
  const errors=[]; page.on("pageerror",e=>errors.push(e.message));
  await page.goto("http://127.0.0.1:8766");
  await page.waitForFunction(()=>window.realityDiagnostics?.().loaded,{timeout:60000});
  const initial=await page.evaluate(()=>window.realityDiagnostics());
  assert(initial.images>=3000); assert.equal(initial.intersections,8);
  const snap=async()=>createHash("sha256").update(await page.screenshot({clip:{x:200,y:150,width:600,height:400}})).digest("hex");
  const a=await snap();
  await page.mouse.move(500,350); await page.mouse.down(); await page.mouse.move(710,390,{steps:12}); await page.mouse.up();
  await page.waitForTimeout(250);const b=await snap();assert.notEqual(a,b,"drag must change rendered pixels");
  await page.locator("#next").click();
  await page.waitForFunction(f=>window.realityDiagnostics().loaded&&window.realityDiagnostics().frame!==f,initial.frame);
  const next=await page.evaluate(()=>window.realityDiagnostics());
  await page.locator("#intersection").selectOption("1");
  await page.waitForFunction(f=>window.realityDiagnostics().loaded&&window.realityDiagnostics().frame!==f,next.frame);
  const other=await page.evaluate(()=>window.realityDiagnostics());
  assert.equal(errors.length,0,errors.join("\n"));
  const result={passed:true,initial,next,other,dragChangedPixels:a!==b,errors};
  mkdirSync("reports",{recursive:true});writeFileSync("reports/viewer-smoke.json",JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}finally{await browser?.close();server.kill();}
