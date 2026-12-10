// 由 tools/build.py 生成，勿手改；版本 bank-3a661883
const V = "bank-3a661883";
self.addEventListener("install", e => {
  const META = ["bank-meta-agent.js", "bank-meta-ai_infra.js", "bank-meta-ai_native.js", "bank-meta-algo.js", "bank-meta-backend.js", "bank-meta-career.js", "bank-meta-cpp.js", "bank-meta-cs_basics.js", "bank-meta-cv_pytorch.js", "bank-meta-deploy.js", "bank-meta-embodied.js", "bank-meta-gongkao.js", "bank-meta-hardware.js", "bank-meta-imaging.js", "bank-meta-mech_auto.js", "bank-meta-project.js", "bank-meta-python.js", "bank-meta-robot.js", "bank-meta-ros2.js", "bank-meta-scene.js", "bank-meta-stm32h747.js"];
  e.waitUntil(caches.open(V).then(c => c.addAll(["./bank.html", "./bank-data.js", "./fsrs-5.4.2.umd.js"].concat(META))));
  self.skipWaiting();
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks =>
    Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
// network-first：每次联网都拿最新 bank.html 并更新缓存；断网时回退缓存
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok && new URL(e.request.url).origin === location.origin) {
      const cp = r.clone();
      caches.open(V).then(c => c.put(e.request, cp));
    }
    return r;
  }).catch(() => caches.match(e.request, {ignoreSearch: true})));
});
