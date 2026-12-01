/* Grok-authored characters/video; local alpha extraction and loop playback. */
(function(root){
'use strict';
const base='assets/mermaids/grok-v1/',count=186,duration=15000,columns=8,rows=6,perSheet=48;
const cache=new Map(),views=new Map();
const reduce=root.matchMedia('(prefers-reduced-motion: reduce)');
function kind(species,variant,accent){
 if(accent)return null;
 if(species==='mermaid'&&variant==='palegreenSilver')return 'green';
 if(species==='monster-mermaid'&&variant==='blackRedSilver')return 'black';
 return null;
}
function wrap(type,fallback){return `<div class="grok-mermaid" data-grok-kind="${type}" aria-hidden="true"><div class="side-view grok-facing"><div class="grok-fallback">${fallback}</div><div class="grok-atlas"></div></div></div>`;}
function images(type){
 if(!cache.has(type))cache.set(type,Promise.all(Array.from({length:4},(_,i)=>new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src=base+type+'-swim-'+i+'.png';}))).catch(()=>null));
 return cache.get(type);
}
function scan(node){
 if(node.nodeType!==1)return;
 const found=node.matches('.grok-mermaid')?[node]:Array.from(node.querySelectorAll('.grok-mermaid'));
 for(const el of found){if(views.has(el))continue;
  const item={el,type:el.dataset.grokKind,atlas:el.querySelector('.grok-atlas'),ready:false,frame:-1,page:-1,offset:Math.random()*duration};views.set(el,item);
  images(item.type).then(loaded=>{if(!loaded||!el.isConnected)return;item.ready=true;paint(item,0);el.classList.add('grok-ready');});
 }
}
function paint(v,frame){
 if(v.frame===frame)return;v.frame=frame;
 const page=Math.floor(frame/perSheet),cell=frame%perSheet;
 if(v.page!==page){v.page=page;v.atlas.style.backgroundImage=`url("${base}${v.type}-swim-${page}.png")`;}
 v.atlas.style.backgroundPosition=`${cell%columns/(columns-1)*100}% ${Math.floor(cell/columns)/(rows-1)*100}%`;
}
function tick(t){
 for(const [el,v]of views){if(!el.isConnected){views.delete(el);continue;}
  if(!v.ready)continue;
  const moving=!document.hidden&&!reduce.matches&&!!el.closest('.swimmer');
  paint(v,moving?Math.floor(((t+v.offset)%duration)/duration*count):0);
 }
 root.requestAnimationFrame(tick);
}
function start(){scan(document.body);new MutationObserver(records=>{for(const record of records)for(const node of record.addedNodes)scan(node);}).observe(document.body,{subtree:true,childList:true});root.requestAnimationFrame(tick);}
root.MermaidPlayback={kind,wrap};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})(window);
