const mk=()=>{const f=function(){};return new Proxy(f,{get:(t,k)=>{if(k===Symbol.toPrimitive)return()=>0;if(k==='then')return undefined;if(k in t)return t[k];if(k==='length')return 0;return t[k]=mk()},apply:()=>mk(),construct:()=>mk(),set:(t,k,v)=>{t[k]=v;return true}})};
const els={};
global.document={querySelector:s=>els[s]||(els[s]=Object.assign(mk(),{textContent:'',innerHTML:'',value:'',style:{},dataset:{}})),querySelectorAll:()=>[],createElement:()=>mk()};
global.THREE=mk();global.matchMedia=()=>({matches:true});global.devicePixelRatio=1;global.requestAnimationFrame=()=>{};global.performance={now:()=>0};
global.ResizeObserver=class{observe(){}};global.addEventListener=()=>{};global.localStorage={getItem:()=>null,setItem(){},length:0,key(){}};global.Image=class{};global.MutationObserver=class{observe(){}};
const fs=require('fs');
const src=(()=>{const h=fs.readFileSync(__dirname+'/../web/index.html','utf8');const m=[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)];return m[m.length-1][1]})();
eval(src.trim().slice(1,-1)+`
;const all=new Set();for(let i=0;i<PRESETS.length;i++){S=clone(PRESETS[i]);buildExport();for(const f of files){const p=__dirname+'/../server/plugins/MythicMobs/'+f.path;fs.mkdirSync(require('path').dirname(p),{recursive:true});fs.writeFileSync(p,f.text)}NEED.forEach(n=>all.add(n))}
console.log([...all].join(','));`);
