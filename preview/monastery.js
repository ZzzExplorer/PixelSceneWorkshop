(() => {
  'use strict';
  const canvas=document.querySelector('#view'),ctx=canvas.getContext('2d'),select=document.querySelector('#scenes');
  const info=document.querySelector('#info'),where=document.querySelector('#where');
  let map=null, picture=null, actor=null, busy=false, cooldown=0, last=0, noticeUntil=0;
  const player={x:0,y:0},keys=new Set();
  const prop=o=>Object.fromEntries([...o.querySelectorAll(':scope > properties > property')].map(p=>[p.getAttribute('name'),p.getAttribute('value')]));
  const items=(root,name)=>[...root.querySelectorAll(':scope > objectgroup')].filter(g=>g.getAttribute('name')===name).flatMap(g=>[...g.querySelectorAll(':scope > object')]).map(o=>({name:o.getAttribute('name')||'',x:+o.getAttribute('x'),y:+o.getAttribute('y'),w:+o.getAttribute('width'),h:+o.getAttribute('height'),props:prop(o)}));
  const overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
  const box=(x,y)=>({x:x-6,y:y-6,w:12,h:12});
  function message(s,ms=3500){info.textContent=s;noticeUntil=performance.now()+ms}
  function loadImage(url){return new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=()=>reject(Error('图片加载失败：'+url));im.src=url})}
  async function loadScene(filename,spawnId){
    if(busy)return;busy=true;
    try{
      const resp=await fetch('../tiled/maps/'+encodeURIComponent(filename));if(!resp.ok)throw Error('无法读取地图：'+filename);
      const doc=new DOMParser().parseFromString(await resp.text(),'application/xml');if(doc.querySelector('parsererror'))throw Error('地图 XML 无法解析');
      const root=doc.documentElement,stem=filename.replace(/\.tmx$/i,''),m={filename,stem,width:+root.getAttribute('width')*+root.getAttribute('tilewidth'),height:+root.getAttribute('height')*+root.getAttribute('tileheight'),entrances:items(root,'Entrance'),spawns:items(root,'SpawnPoint'),collisions:items(root,'Collision'),interactions:items(root,'Interaction'),props:prop(root)};
      const pic=await loadImage('../reports/new_maps_preview/'+encodeURIComponent(stem)+'.png');
      const spawn=m.spawns.find(o=>o.props.entranceId===spawnId)||m.spawns[0];if(!spawn)throw Error(filename+' 没有出生点');
      picture=pic;map=m;player.x=spawn.x+spawn.w/2;player.y=spawn.y+spawn.h/2;canvas.width=m.width;canvas.height=m.height;ctx.imageSmoothingEnabled=false;
      select.value=filename;where.textContent=m.props.sceneName||stem;cooldown=.65;message('进入 '+(m.props.sceneName||stem)+'。');
    }catch(e){message(e.message,10000);console.error(e)}finally{busy=false}
  }
  function blocked(x,y){const b=box(x,y);return b.x<0||b.y<0||b.x+b.w>map.width||b.y+b.h>map.height||map.collisions.some(o=>overlap(b,o))}
  function move(dt){
    let dx=(keys.has('ArrowRight')||keys.has('d')?1:0)-(keys.has('ArrowLeft')||keys.has('a')?1:0),dy=(keys.has('ArrowDown')||keys.has('s')?1:0)-(keys.has('ArrowUp')||keys.has('w')?1:0);if(dx&&dy){dx*=Math.SQRT1_2;dy*=Math.SQRT1_2}
    const step=Math.min(dt,.05)*88; if(!blocked(player.x+dx*step,player.y))player.x+=dx*step;if(!blocked(player.x,player.y+dy*step))player.y+=dy*step;
    if(cooldown>0){cooldown-=dt;return}const door=map.entrances.find(o=>overlap(box(player.x,player.y),o));if(door&&!busy){keys.clear();loadScene(door.props.targetMap,door.props.targetEntrance)}
  }
  function interact(){if(!map)return;const area={x:player.x-25,y:player.y-25,w:50,h:50};const o=map.interactions.find(p=>overlap(area,p));if(!o){message('附近没有可交互的对象。');return}const text={pray:'在祭坛前安静祈祷。',eat:'这里可以取餐或用餐。',study:'在这里学习。',play:'可以使用球场器材。',inspect:'查看：'+o.name};message(text[o.props.action]||('查看：'+o.name))}
  function frame(t){const dt=last?Math.min((t-last)/1000,.05):0;last=t;if(map&&picture){if(!busy)move(dt);ctx.clearRect(0,0,canvas.width,canvas.height);ctx.drawImage(picture,0,0);if(actor)ctx.drawImage(actor,0,0,32,32,Math.round(player.x-16),Math.round(player.y-25),32,32);if(t>noticeUntil)info.textContent='方向键或 WASD 移动，靠近入口自动切换，E 查看交互点。'}requestAnimationFrame(frame)}
  addEventListener('keydown',e=>{const k=e.key.length===1?e.key.toLowerCase():e.key;if(['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','w','a','s','d','e'].includes(k))e.preventDefault();if(k==='e'&&!e.repeat)interact();else keys.add(k)});addEventListener('keyup',e=>keys.delete(e.key.length===1?e.key.toLowerCase():e.key));addEventListener('blur',()=>keys.clear());
  select.addEventListener('change',()=>loadScene(select.value));
  Promise.all([fetch('monastery_scenes.json').then(r=>r.json()),loadImage('../assets/animation/anim_idle_anim.png')]).then(([scenes,im])=>{actor=im;for(const s of scenes){const o=document.createElement('option');o.value=s.file;o.textContent=s.name;select.append(o)}return loadScene('New_garden.tmx','修道院正门')}).catch(e=>message(e.message,10000));requestAnimationFrame(frame);
})();
