/* 오프라인·빠른 재방문용 서비스 워커
   - 화면 뼈대(index.html)와 뉴스는 네트워크 먼저(새 내용), 안 되면 저장본
   - 데이터·아이콘·라이브러리는 저장본 먼저 보여 주고 뒤에서 새로 받아 둠
   - 네이버 지도 그림·주소 검색은 저장하지 않음(이용 조건, 용량)
   배포 때 __BUILD__ 를 커밋 번호로 바꿔, 새 배포가 올라가면 옛 저장본을 지운다
   - 배포 전(내 컴퓨터 사본)에는 번호가 안 바뀌므로 모든 파일을 네트워크 먼저 받는다(옛 자료가 남지 않게) */
const VERSION = "__BUILD__";
const LOCAL = VERSION === "__" + "BUILD__";   // 배포 때 바꾸는 표시가 그대로면 내 컴퓨터 사본
const CACHE = "redev-" + VERSION;
const CORE = [
  "./", "./index.html", "./manifest.webmanifest",
  "./data/config.js", "./data/data.js", "./data/news.js", "./data/cases.js", "./data/builders.js", "./data/signals.js",
  "./data/model.js", "./data/small.js", "./data/bldg/index.js", "./data/block.js", "./data/block_model.js", "./data/plans.js", "./data/dongs.js", "./data/attention.js", "./about.html",
  "./img/icon-192.png", "./img/icon-512.png",
  "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.js",
];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.all(CORE.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("redev-") && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

const NO_CACHE = /pstatic\.net|map\.naver\.com|ntruss\.com|naver\.net|cloudflareinsights/;
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || NO_CACHE.test(req.url)) return;
  const url = new URL(req.url);
  const fresh = LOCAL || req.mode === "navigate" || /\/(index\.html)?$/.test(url.pathname) || /news\.js$|config\.js$/.test(url.pathname);
  if (fresh) {
    e.respondWith((LOCAL && req.mode !== "navigate" ? fetch(req, { cache: "no-cache" }) : fetch(req)).then(r => { const cp = r.clone(); caches.open(CACHE).then(c => c.put(req, cp)); return r; })
      .catch(() => caches.match(req).then(r => r || caches.match("./index.html"))));
    return;
  }
  e.respondWith(caches.match(req).then(hit => {
    const net = fetch(req).then(r => { if (r && (r.ok || r.type === "opaque")) { const cp = r.clone(); caches.open(CACHE).then(c => c.put(req, cp)); } return r; }).catch(() => hit);
    return hit || net;
  }));
});
