const {chromium}=require("playwright"),fs=require("fs");
(async()=>{const b=await chromium.launch();const jobs=JSON.parse(fs.readFileSync("out/jobs.json"));
for(const [n,W,H] of jobs){const svg=fs.readFileSync(`out/svg/${n}.svg`,"utf8");
 const p=await b.newPage();await p.setContent(`<style>@page{size:${W}in ${H}in;margin:0}html,body{margin:0;padding:0}svg{display:block}</style>${svg}`);
 await p.pdf({path:`out/rgb/${n}.pdf`,width:`${W}in`,height:`${H}in`,printBackground:true,pageRanges:"1"});await p.close();}
await b.close()})();
