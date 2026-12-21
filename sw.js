// 갤럭시(크롬·삼성 인터넷)에서 '바로 설치'가 뜨게 하는 작은 파일.
// 늘 인터넷에서 새로 받고, 인터넷이 끊겼을 때만 마지막으로 본 화면을 보여 준다.
const C = 'oil-v1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(clients.claim()));
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || new URL(r.url).origin !== location.origin) return;
  e.respondWith(fetch(r).then(res => {
    if (res.ok) { const c = res.clone(); caches.open(C).then(x => x.put(r, c)); }
    return res;
  }).catch(() => caches.match(r, { ignoreSearch: true })));
});
