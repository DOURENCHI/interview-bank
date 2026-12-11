// 由 tools/build.py 生成，勿手改；版本 bank-c40f7f70
const V = "bank-c40f7f70";
self.addEventListener("install", e => {
  const META = ["bank-meta-agent.js", "bank-meta-ai_infra.js", "bank-meta-ai_native.js", "bank-meta-algo.js", "bank-meta-backend.js", "bank-meta-career.js", "bank-meta-cpp.js", "bank-meta-cs_basics.js", "bank-meta-cv_pytorch.js", "bank-meta-deploy.js", "bank-meta-embodied.js", "bank-meta-gongkao.js", "bank-meta-hardware.js", "bank-meta-imaging.js", "bank-meta-mech_auto.js", "bank-meta-project.js", "bank-meta-python.js", "bank-meta-robot.js", "bank-meta-ros2.js", "bank-meta-scene.js", "bank-meta-stm32h747.js"];
  const CARDS = ["bank-cards-0.js", "bank-cards-1.js", "bank-cards-10.js", "bank-cards-11.js", "bank-cards-12.js", "bank-cards-13.js", "bank-cards-14.js", "bank-cards-15.js", "bank-cards-16.js", "bank-cards-17.js", "bank-cards-18.js", "bank-cards-19.js", "bank-cards-2.js", "bank-cards-20.js", "bank-cards-21.js", "bank-cards-22.js", "bank-cards-23.js", "bank-cards-24.js", "bank-cards-25.js", "bank-cards-26.js", "bank-cards-27.js", "bank-cards-28.js", "bank-cards-29.js", "bank-cards-3.js", "bank-cards-30.js", "bank-cards-31.js", "bank-cards-32.js", "bank-cards-33.js", "bank-cards-34.js", "bank-cards-35.js", "bank-cards-36.js", "bank-cards-37.js", "bank-cards-38.js", "bank-cards-39.js", "bank-cards-4.js", "bank-cards-40.js", "bank-cards-41.js", "bank-cards-42.js", "bank-cards-43.js", "bank-cards-44.js", "bank-cards-45.js", "bank-cards-46.js", "bank-cards-47.js", "bank-cards-48.js", "bank-cards-49.js", "bank-cards-5.js", "bank-cards-50.js", "bank-cards-51.js", "bank-cards-52.js", "bank-cards-53.js", "bank-cards-54.js", "bank-cards-55.js", "bank-cards-56.js", "bank-cards-57.js", "bank-cards-58.js", "bank-cards-59.js", "bank-cards-6.js", "bank-cards-60.js", "bank-cards-61.js", "bank-cards-62.js", "bank-cards-63.js", "bank-cards-7.js", "bank-cards-8.js", "bank-cards-9.js"];
  e.waitUntil(caches.open(V).then(c => c.addAll(["./bank.html", "./bank-data.js", "./fsrs-5.4.2.umd.js"].concat(META).concat(CARDS))));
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
