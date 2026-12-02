"""Read-only rendered-page adapters. No cookies, tokens or private API calls."""

INSTAGRAM_CHROME = r'''(()=>{
 if(location.hostname!=='www.instagram.com'&&location.hostname!=='instagram.com')return;
 if(location.pathname.startsWith('/accounts/login')||location.pathname.startsWith('/challenge'))return;
 for(const a of document.querySelectorAll('a[href]')){
  const path=new URL(a.href,location.href).pathname;
  if(['/reels/','/explore/','/create/select/'].includes(path))a.style.display='none';
 }
})()'''

INSTAGRAM_TRAY = r'''JSON.stringify((()=>{
 if(location.hostname!=='www.instagram.com'&&location.hostname!=='instagram.com')return [];
 if(location.pathname!=='/')return null;
 const rows=[],seen=new Set(),nodes=[];
 const candidates=[...document.querySelectorAll('a[href*="/stories/"],button,[role="button"]')];
 for(const el of candidates){
  const img=el.querySelector('img');if(!img)continue;
  const rect=img.getBoundingClientRect();if(rect.width<24||rect.width>120||rect.height<24||rect.height>120)continue;
  const href=el.getAttribute('href')||'';
  const label=(el.getAttribute('aria-label')||'')+' '+(img.alt||'');
  const ring=!!el.querySelector('canvas');
  if(!href.includes('/stories/')&&!ring&&!/\bstory\b|\bstories\b|истори|сторис/i.test(label))continue;
  let name=href.includes('/stories/')?href.split('/stories/')[1].split('/')[0]:
   (img.alt||'').replace(/'s profile picture.*$/i,'').replace(/^Фото профиля\s*/i,'').trim();
  if(!name)name=(el.innerText||'').trim().split('\n')[0];
  if(!name||name==='highlights'||seen.has(name))continue;
  const key='story-'+rows.length;el.setAttribute('data-kaito-story',key);
  let ringImage='';try{ringImage=el.querySelector('canvas')?.toDataURL('image/png')||''}catch{}
  rows.push({name:name.slice(0,100),key,ring:ringImage,cover:img.currentSrc||img.src,url:href.includes('/stories/')?new URL(href,location.href).href:''});
  nodes.push(el);seen.add(name);if(rows.length>=50)break;
 }
 // Keep the real story carousel, hiding the feed only after finding it.
 // Never modify a login, challenge, Direct, notification or story page.
 document.querySelectorAll('[data-kaito-feed-hidden]').forEach(e=>{e.style.display=e.getAttribute('data-kaito-feed-hidden');e.removeAttribute('data-kaito-feed-hidden')});
 if(nodes.length){
  let tray=nodes[0];while(tray.parentElement&&tray.parentElement!==document.body&&!nodes.every(n=>tray.contains(n)))tray=tray.parentElement;
  for(let keep=tray;keep&&keep.parentElement&&keep.parentElement!==document.body;keep=keep.parentElement){
   for(const sibling of keep.parentElement.children){
    if(sibling===keep||['STYLE','SCRIPT','LINK'].includes(sibling.tagName)||sibling.getAttribute('role')==='dialog')continue;
    sibling.setAttribute('data-kaito-feed-hidden',sibling.style.display);sibling.style.display='none';
    sibling.querySelectorAll('video,audio').forEach(media=>media.pause());
   }
  }
 }
 return rows;
})())'''

TELEGRAM_CHATS = r'''JSON.stringify((()=>{
 if(location.hostname!=='web.telegram.org')return null;
 const list=document.querySelector('#chatlist, .chatlist');
 if(!list){const auth=document.querySelector('#auth-pages');return auth&&auth.getClientRects().length?{login:true}:null;}
 const rows=[],seen=new Set();
 for(const el of list.querySelectorAll('a.chatlist-chat[data-peer-id]')){
  const id=el.getAttribute('data-peer-id');if(!/^-?\d+$/.test(id)||seen.has(id))continue;
  const title=el.querySelector('.peer-title,.dialog-title');if(!title)continue;
  const name=(title.textContent||'').trim();if(!name)continue;
  const preview=el.querySelector('.dialog-subtitle,.last-message');
  const badge=el.querySelector('.dialog-unread,.badge-unread,.unread');
  const img=el.querySelector('img');
  rows.push({id,name,href:el.getAttribute('href')||'',preview:(preview?.textContent||'').trim().slice(0,300),unread:Number.parseInt(badge?.textContent||'0')||0,cover:img?.src||''});seen.add(id);
  if(rows.length>=100)break;
 }
 return rows;
})())'''

TELEGRAM_MESSAGES = r'''JSON.stringify((()=>{
 const host=document.querySelector('#column-center .bubbles');if(!host)return null;
 const peer=host.getAttribute('data-peer-id')||document.querySelector('#column-center [data-peer-id]')?.getAttribute('data-peer-id')||location.hash.slice(1);
 const rows=[];
 for(const el of host.querySelectorAll('.bubble[data-mid]')){
  const content=el.querySelector('.message .translatable-message,.message-text,.message');if(!content)continue;
  rows.push({id:el.getAttribute('data-mid'),text:(content.innerText||'').trim().slice(0,10000),mine:el.classList.contains('is-out'),pending:el.classList.contains('is-sending')});
 }
 return {peer,messages:rows.slice(-50)};
})())'''
