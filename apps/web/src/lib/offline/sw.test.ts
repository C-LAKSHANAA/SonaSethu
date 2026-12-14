import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

/** Guards the service worker's precache asset pattern (a ")" bug once skipped every in-app page). */
const src = readFileSync(resolve(process.cwd(), "public/sw.js"), "utf8"); // vitest runs from apps/web
const m = /const ASSET_RE = (\/.+\/g);/.exec(src);
const ASSET_RE = new Function(`return ${m![1]}`)() as RegExp;

describe("sw.js precache asset pattern", () => {
  it("captures chunk paths inside route groups and escaped JSON", () => {
    const html = `<script src="/_next/static/chunks/app/(app)/water-test/page-150e.js" async></script>
      <link rel="stylesheet" href="/_next/static/css/a1b2.css"/>
      self.__next_f.push([1,"2:[\\"/_next/static/chunks/app/(app)/khata/page-1.js\\"]"])`;
    expect(html.match(ASSET_RE)).toEqual([
      "/_next/static/chunks/app/(app)/water-test/page-150e.js",
      "/_next/static/css/a1b2.css",
      "/_next/static/chunks/app/(app)/khata/page-1.js",
    ]);
  });

  it("never caches the ledger API or private-link pages", () => {
    expect(src).toContain("url.origin !== self.location.origin) return;");
    expect(src).toMatch(/NO_STORE = \/\^\\\/\(track\|lot\|verify\|credential\)\\\/\//);
  });
});
