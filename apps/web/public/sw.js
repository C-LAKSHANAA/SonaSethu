/* SonaSetu service worker.
 *
 * Caches the app itself (page shells and static files) so screens open with no network.
 * It NEVER caches API responses: personal data offline is kept per person by the app
 * (src/lib/offline) and wiped at logout. Pages opened from secret links (/track, /lot,
 * /verify, /credential) are not stored, so their tokens are not kept on the device.
 * Bump VERSION on every release to drop old caches.
 */
const VERSION = "v2";
const SHELL = `sonasetu-shell-${VERSION}`;
const STATIC = `sonasetu-static-${VERSION}`;
const PAGES = [
  "/", "/login", "/offline", "/khata", "/approvals", "/load", "/passport", "/jobs", "/jobs/new",
  "/scale-check", "/water-test", "/karigars", "/capture",
];
const FILES = ["/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/apple-touch-icon.png"];
const NO_STORE = /^\/(track|lot|verify|credential)\//;
// Route groups put parentheses in chunk paths, e.g. /_next/static/chunks/app/(app)/khata/page-x.js,
// so stop only at quotes, whitespace or a backslash (escaped JSON inside the page).
const ASSET_RE = /\/_next\/static\/[^"'\s\\]+/g;

async function precache() {
  const shell = await caches.open(SHELL);
  const stat = await caches.open(STATIC);
  const assets = new Set();
  for (const path of PAGES) {
    try {
      const res = await fetch(path, { cache: "reload", credentials: "same-origin" });
      if (!res.ok) continue;
      const html = await res.clone().text();
      await shell.put(path, res);
      for (const m of html.matchAll(ASSET_RE)) assets.add(m[0]);
    } catch (_) {
      /* offline during install: the page is cached on first visit instead */
    }
  }
  await Promise.all(FILES.map((f) => shell.add(f).catch(() => undefined)));
  await Promise.all([...assets].map((a) => stat.add(a).catch(() => undefined)));
}

self.addEventListener("install", (event) => {
  event.waitUntil(precache().then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("sonasetu-") && k !== SHELL && k !== STATIC).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

async function cacheFirst(req, cacheName) {
  const hit = await caches.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok) (await caches.open(cacheName)).put(req, res.clone());
  return res;
}

async function navigate(req, url) {
  try {
    const res = await fetch(req);
    if (res.ok && !NO_STORE.test(url.pathname)) (await caches.open(SHELL)).put(url.pathname, res.clone());
    return res;
  } catch (_) {
    return (await caches.match(url.pathname)) || (await caches.match("/offline")) || Response.error();
  }
}

async function rsc(req) {
  try {
    return await fetch(req);
  } catch (_) {
    // Let Next.js fall back to a full page load, which the navigate handler can serve from cache.
    return Response.error();
  }
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // the ledger API is never touched here
  if (url.pathname.startsWith("/api/")) return;

  if (url.pathname.startsWith("/_next/static/")) {
    event.respondWith(cacheFirst(req, STATIC));
  } else if (req.mode === "navigate") {
    event.respondWith(navigate(req, url));
  } else if (req.headers.get("RSC") === "1" || url.searchParams.has("_rsc")) {
    event.respondWith(rsc(req));
  } else if (FILES.includes(url.pathname) || url.pathname.startsWith("/icons/")) {
    event.respondWith(cacheFirst(req, SHELL));
  }
});
