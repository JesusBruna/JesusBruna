// node render_pdf.js <dir con .html>  -> un PDF de una sola página por cada HTML (ancho 1080 px) + JPG de vista previa opcional (--jpg)
const { chromium } = require('playwright'); const fs=require('fs'); const path=require('path');
(async()=>{
  const dir=process.argv[2]; const jpg=process.argv.includes('--jpg');
  const b=await chromium.launch(); const pg=await b.newPage({viewport:{width:1080,height:1200}});
  for (const f of fs.readdirSync(dir).filter(f=>f.endsWith('.html')).sort()){
    const src=path.join(dir,f); await pg.goto('file://'+path.resolve(src)); await pg.waitForTimeout(100);
    const h=await pg.evaluate(()=>Math.ceil(document.documentElement.scrollHeight));
    await pg.pdf({path:src.replace(/\.html$/,'.pdf'),width:'1080px',height:(h+2)+'px',printBackground:true,pageRanges:'1'});
    if(jpg) await pg.screenshot({path:src.replace(/\.html$/,'.jpg'),fullPage:true,type:'jpeg',quality:80});
  }
  await b.close();
})();
