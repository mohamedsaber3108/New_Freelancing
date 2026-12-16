// Spec 15 task 1: generated Open Graph card per entity and list page, disk cache with a size cap,
// SSR meta on the catalog list pages. Needs a Node with type stripping (22.6+ with
// --experimental-strip-types, or 23.6+).
import assert from "node:assert/strict";
import {
  existsSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  statSync,
  utimesSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

const og = await import("../src/server/og-image.ts");
const { generatedOgImage, OG_LIST_PAGES } = await import("../src/components/seo/json-ld.ts");
const { LIST_META, ENTITY_LABEL } = await import("../src/components/seo/list-meta.ts");

const read = (p) => readFileSync(p, "utf8");
const FONT_DIR = "src/server/og-fonts";
const font = (file, name, weight) => ({
  name,
  data: new Uint8Array(readFileSync(join(FONT_DIR, file))),
  weight,
  style: "normal",
});
const fonts = [
  font("readex-pro-latin-400-normal.woff", og.OG_FONT_LATIN, 400),
  font("readex-pro-latin-700-normal.woff", og.OG_FONT_LATIN, 700),
  font("readex-pro-arabic-400-normal.woff", og.OG_FONT_ARABIC, 400),
  font("readex-pro-arabic-700-normal.woff", og.OG_FONT_ARABIC, 700),
];

/** Width and height from the PNG IHDR chunk. */
function pngSize(bytes) {
  const b = Buffer.from(bytes);
  assert.equal(b.subarray(0, 8).toString("hex"), "89504e470d0a1a0a", "PNG signature");
  return { width: b.readUInt32BE(16), height: b.readUInt32BE(20) };
}

test("the card renders as a 1200x630 PNG in English and in Arabic", async () => {
  for (const card of [
    {
      title: "Ada Lovelace — Senior React engineer",
      description: "Builds web apps.",
      label: "Talent",
      lang: "en",
    },
    {
      title: "مصمم واجهات في القاهرة",
      description: "أبني تطبيقات الويب والجوال.",
      label: "الكفاءات",
      lang: "ar",
    },
  ]) {
    const png = await og.renderOgPng(card, fonts);
    assert.deepEqual(pngSize(png), { width: 1200, height: 630 }, card.lang);
    assert.ok(png.byteLength > 10_000, "the card has drawn content");
  }
});

test("Arabic text is drawn with the Arabic font, not as missing-glyph boxes", async () => {
  // With only the Latin font, Arabic falls back to .notdef boxes; the Arabic font must change the
  // picture. Compare the same Arabic card with and without the Arabic files.
  const card = { title: "خدمة تصميم", description: "وصف", label: "خدمة", lang: "ar" };
  const withArabic = await og.renderOgPng(card, fonts);
  const latinOnly = await og.renderOgPng(card, fonts.slice(0, 2));
  assert.notDeepEqual(Buffer.from(withArabic), Buffer.from(latinOnly));
});

test("an Arabic card is laid out right to left, an English one left to right", () => {
  const ar = JSON.stringify(og.ogTree({ title: "t", description: "d", label: "l", lang: "ar" }));
  const en = JSON.stringify(og.ogTree({ title: "t", description: "d", label: "l", lang: "en" }));
  assert.match(ar, /"textAlign":"right"/);
  assert.doesNotMatch(ar, /"textAlign":"left"/);
  assert.match(en, /"textAlign":"left"/);
});

test("long titles and descriptions are clipped on a word edge with an ellipsis", () => {
  const long = "word ".repeat(60).trim();
  const out = og.clip(long, 90);
  assert.ok(Array.from(out).length <= 90);
  assert.ok(out.endsWith("…"));
  assert.ok(!out.includes("wor…"), "cut on a word edge");
  assert.equal(og.clip("  short   text ", 90), "short text");
  // Arabic is counted by code points, not UTF-16 units.
  assert.equal(Array.from(og.clip("م".repeat(200), 50)).length, 50);
});

test("the disk cache serves a hit without rendering again and renders once for a burst", async () => {
  const dir = mkdtempSync(join(tmpdir(), "og-test-"));
  const opts = { dir, maxBytes: 1024 * 1024, ttlMs: 60_000 };
  let renders = 0;
  const render = async () => {
    renders += 1;
    return new Uint8Array([1, 2, 3, 4]);
  };
  const key = og.ogCacheKey("talent", "ada", "en");
  const burst = await Promise.all([1, 2, 3].map(() => og.cachedOgPng(opts, key, render)));
  assert.equal(renders, 1);
  for (const b of burst) assert.deepEqual([...b], [1, 2, 3, 4]);
  assert.deepEqual([...(await og.cachedOgPng(opts, key, render))], [1, 2, 3, 4]);
  assert.equal(renders, 1, "second request is a cache hit");
  assert.ok(existsSync(join(dir, `${key}.png`)));
  assert.equal(readdirSync(dir).filter((n) => n.endsWith(".tmp")).length, 0, "no temp files left");
});

test("a cached file older than the lifetime is rendered again", async () => {
  const dir = mkdtempSync(join(tmpdir(), "og-test-"));
  const opts = { dir, maxBytes: 1024 * 1024, ttlMs: 1000 };
  const key = og.ogCacheKey("service", "seo", "ar");
  writeFileSync(join(dir, `${key}.png`), Buffer.from([9]));
  const old = new Date(Date.now() - 5000);
  utimesSync(join(dir, `${key}.png`), old, old);
  assert.equal(await og.readOgCache(opts, key), null);
  const fresh = await og.cachedOgPng(opts, key, async () => new Uint8Array([7]));
  assert.deepEqual([...fresh], [7]);
});

test("the cache folder stays under its size cap, oldest files removed first", async () => {
  const dir = mkdtempSync(join(tmpdir(), "og-test-"));
  const opts = { dir, maxBytes: 2500, ttlMs: 60_000 };
  for (let i = 0; i < 5; i += 1) {
    await og.writeOgCache(opts, `k${i}`, new Uint8Array(1000));
    const t = new Date(Date.now() - (10 - i) * 1000);
    utimesSync(join(dir, `k${i}.png`), t, t);
  }
  const left = readdirSync(dir).filter((n) => n.endsWith(".png"));
  const total = left.reduce((s, n) => s + statSync(join(dir, n)).size, 0);
  assert.ok(total <= 2500, `total ${total}`);
  assert.ok(left.includes("k4.png"), "newest kept");
  assert.ok(!left.includes("k0.png"), "oldest removed");
  // A single image larger than the cap is never written.
  await og.writeOgCache(opts, "huge", new Uint8Array(5000));
  assert.ok(!existsSync(join(dir, "huge.png")));
});

test("the cache key changes with the language and the identity", () => {
  const a = og.ogCacheKey("talent", "ada", "en");
  assert.notEqual(a, og.ogCacheKey("talent", "ada", "ar"));
  assert.notEqual(a, og.ogCacheKey("service", "ada", "en"));
  assert.match(a, /^[0-9a-f]{40}$/);
});

test("generated card URLs exist only for known kinds and safe identifiers", () => {
  const site = "https://site.test";
  assert.equal(
    generatedOgImage(site, "talent", "ada", "ar"),
    "https://site.test/og/talent/ada?lang=ar",
  );
  assert.equal(
    generatedOgImage(site, "service", "seo-audit"),
    "https://site.test/og/service/seo-audit?lang=en",
  );
  assert.equal(
    generatedOgImage(site, "list", "services", "en"),
    "https://site.test/og/list/services?lang=en",
  );
  for (const [kind, ident] of [
    ["list", "admin"],
    ["user", "ada"],
    ["talent", "../etc"],
    ["talent", "a b"],
    ["talent", ""],
    ["talent", "x".repeat(200)],
  ]) {
    assert.equal(generatedOgImage(site, kind, ident), undefined, `${kind}/${ident}`);
  }
});

test("every list page has English and Arabic title, description and label", () => {
  assert.deepEqual(Object.keys(LIST_META).sort(), [...OG_LIST_PAGES].sort());
  for (const [page, entry] of Object.entries(LIST_META)) {
    assert.match(entry.path, /^\/[a-z-]+$/, page);
    for (const lang of ["en", "ar"]) {
      for (const field of ["title", "description", "label"]) {
        assert.ok(entry[lang][field].trim().length > 2, `${page}.${lang}.${field}`);
      }
    }
    assert.match(entry.ar.title, /[\u0600-\u06FF]/, `${page} Arabic title is Arabic`);
  }
  for (const kind of ["talent", "service", "solution", "team", "expert"]) {
    assert.ok(ENTITY_LABEL[kind]?.en && ENTITY_LABEL[kind]?.ar, kind);
  }
});

test("catalog list routes build their head on the server from ?lang with the list card", () => {
  const files = {
    talent: "src/routes/talent.index.tsx",
    services: "src/routes/services.index.tsx",
    solutions: "src/routes/solutions.index.tsx",
    teams: "src/routes/teams.index.tsx",
    experts: "src/routes/experts.index.tsx",
    categories: "src/routes/categories.tsx",
  };
  for (const [page, file] of Object.entries(files)) {
    assert.match(read(file), new RegExp(`\\.\\.\\.listRoute\\("${page}"\\)`), file);
  }
  const head = read("src/components/seo/catalog-head.ts");
  assert.match(head, /export function listRoute/);
  assert.match(head, /validateSearch: validateLangSearch/);
  assert.match(head, /generatedOgImage\(SITE_URL, "list", page, lang\)/);
});

test("detail pages fall back to the generated card when there is no uploaded image", () => {
  const head = read("src/components/seo/catalog-head.ts");
  assert.match(
    head,
    /ogImageFor\(loaded\) \?\?\s*\(loaded\.ident \? generatedOgImage\(SITE_URL, loaded\.kind, loaded\.ident, loaded\.lang\)/,
  );
  assert.match(head, /\{ \.\.\.loaded, ident: id, lang: deps\.lang \}/);
});

test("the card route is a server handler that 404s unknown or private entities", () => {
  const route = read("src/routes/og.$kind.$ident.tsx");
  assert.match(route, /createFileRoute\("\/og\/\$kind\/\$ident"\)/);
  assert.match(route, /server: \{\s*handlers: \{\s*GET:/);
  assert.match(route, /if \(!meta\) return notFound\(\)/);
  assert.match(route, /OG_IDENT_RE\.test\(ident\)/);
  assert.match(route, /"Content-Type": "image\/png"/);
  assert.match(route, /OG_CACHE_MAX_MB/);
});

test("only a node-server build bundles the native renderer; other targets get the stub", async () => {
  const config = read("vite.config.ts");
  assert.match(
    config,
    /"@resvg\/resvg-js": fileURLToPath\(\s*new URL\("\.\/src\/server\/resvg-unavailable\.ts"/,
  );
  assert.match(config, /preset\.startsWith\("node"\)/);
  const stub = await import("../src/server/resvg-unavailable.ts");
  assert.throws(() => new stub.Resvg(), /node-server/);
  // The Docker image builds with the node-server preset, so production has the real renderer.
  assert.match(read("Dockerfile.frontend"), /NITRO_PRESET=node-server/);
});

test("the font is vendored with its licence and is the same file as the npm package", () => {
  const licence = read(join(FONT_DIR, "OFL.txt"));
  assert.match(licence, /SIL Open Font License, Version 1\.1/);
  for (const f of readdirSync(FONT_DIR).filter((n) => n.endsWith(".woff"))) {
    const pkg = join("node_modules/@fontsource/readex-pro/files", f);
    if (existsSync(pkg)) assert.deepEqual(readFileSync(join(FONT_DIR, f)), readFileSync(pkg), f);
  }
  assert.match(read("docs/dependencies.md"), /\| satori \|/);
  assert.match(read("docs/dependencies.md"), /\| @resvg\/resvg-js \|/);
});
