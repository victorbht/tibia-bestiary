// Only the offline tools and their static dependencies are precached. Never cache API data.
export function offlineFiles(bundle) {
  const files = new Set(['/offline.html', '/manifest.webmanifest', '/icons/tracker-192.png', '/icons/tracker-512.png', '/icons/tracker-maskable-512.png', '/icons/apple-touch-icon.png']);
  const visited = new Set();
  function visit(name) {
    if (visited.has(name)) return;
    visited.add(name);
    const chunk = bundle[name];
    if (!chunk || chunk.type !== 'chunk') throw Error(`Offline dependency missing: ${name}`);
    files.add('/' + name);
    for (const css of chunk.viteMetadata?.importedCss ?? []) files.add('/' + css);
    for (const dependency of [...chunk.imports, ...chunk.dynamicImports]) visit(dependency);
  }
  const entry = Object.values(bundle).find(item => item.type === 'chunk' && item.isEntry && item.name === 'offline');
  if (!entry) throw Error('Offline tools entry was not built.');
  visit(entry.fileName);
  return [...files].sort();
}

export function serviceWorkerSource(files, version) {
  return `const CACHE = ${JSON.stringify('tibia-tracker-offline-' + version)};
const FILES = ${JSON.stringify(files)};
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(FILES.map(url => new Request(url, {cache:'reload',credentials:'omit'})))));
});
self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name.startsWith('tibia-tracker-offline-') && name !== CACHE) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});
self.addEventListener('message', event => {
  if (event.data?.type === 'ACTIVATE_UPDATE') self.skipWaiting();
});
self.addEventListener('push',event=>{
  event.waitUntil((async()=>{
    let data;try{data=event.data?.json()}catch{return}
    if(!data||data.kind!=='stamina')return;
    await self.registration.showNotification(String(data.title||'Stamina · Tibia Tracker'),{body:String(data.body||'Sua meta prevista de stamina foi atingida.'),icon:'/icons/tracker-192.png',badge:'/icons/tracker-192.png',tag:String(data.tag||'stamina'),data:{url:Number.isSafeInteger(data.character_id)&&data.character_id>0?'/?stamina=1&stamina_character='+data.character_id:'/?stamina=1'}});
  })());
});
self.addEventListener('notificationclick',event=>{
  event.notification.close();
  event.waitUntil((async()=>{
    const raw=event.notification.data?.url||'/?stamina=1';
    let target=new URL(raw,self.location.origin);if(target.origin!==self.location.origin||target.pathname!=='/')target=new URL('/?stamina=1',self.location.origin);
    const windows=await self.clients.matchAll({type:'window',includeUncontrolled:true});
    const existing=windows.find(client=>new URL(client.url).origin===self.location.origin);
    if(existing){await existing.focus();await existing.navigate(target.href);return}
    await self.clients.openWindow(target.href);
  })());
});
self.addEventListener('fetch', event => {
  const request = event.request, url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin || request.headers.has('authorization')) return;
  const navigation = request.mode === 'navigate' && ['/', '/index.html', '/offline.html'].includes(url.pathname);
  const staticFile = !url.search && FILES.includes(url.pathname);
  if (!navigation && !staticFile) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    if (navigation) {
      try {
        const response = await fetch(request);
        if (response.status < 500) return response;
      } catch {}
      return await cache.match('/offline.html') || new Response('Conexão indisponível. Tente novamente.', {status:503,headers:{'Content-Type':'text/plain; charset=utf-8'}});
    }
    return await cache.match(url.pathname) || fetch(request);
  })());
});
`;
}
