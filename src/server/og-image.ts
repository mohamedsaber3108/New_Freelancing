/**
 * Generated Open Graph image (1200x630 PNG) for a provider, service or list page.
 *
 * Pure module: no Vite imports and no "@/" aliases, so `node --test` can load it. The fonts come
 * in as arguments (see og-fonts.ts). satori lays the card out as SVG and resvg draws it to PNG;
 * both are loaded on first use so a request that never asks for an image does not pay for them.
 */
import { createHash } from "node:crypto";
import { mkdir, readdir, readFile, rename, stat, unlink, writeFile } from "node:fs/promises";
import { join } from "node:path";

export const OG_WIDTH = 1200;
export const OG_HEIGHT = 630;

/** Two names so satori uses the Arabic file as the fallback for glyphs the Latin one lacks. */
export const OG_FONT_LATIN = "Readex Pro Latin";
export const OG_FONT_ARABIC = "Readex Pro Arabic";

export type OgLang = "en" | "ar";

export type OgCard = {
  title: string;
  description: string;
  /** Small label above the title, for example "Talent". */
  label: string;
  lang: OgLang;
};

export type OgFont = {
  name: typeof OG_FONT_LATIN | typeof OG_FONT_ARABIC;
  data: Uint8Array;
  weight: 400 | 700;
  style: "normal";
};

const TITLE_MAX = 90;
const DESCRIPTION_MAX = 170;

/** Cut to `max` characters on a word edge and add an ellipsis. Works on code points. */
export function clip(text: string, max: number): string {
  const chars = Array.from(text.replace(/\s+/g, " ").trim());
  if (chars.length <= max) return chars.join("");
  const cut = chars.slice(0, max - 1).join("");
  const space = cut.lastIndexOf(" ");
  return `${(space > max * 0.6 ? cut.slice(0, space) : cut).trimEnd()}…`;
}

type El = { type: string; props: { style?: Record<string, unknown>; children?: unknown } };
const el = (type: string, style: Record<string, unknown>, children?: unknown): El => ({
  type,
  props: { style, ...(children === undefined ? {} : { children }) },
});

/** The satori element tree for a card. Arabic cards are laid out right to left. */
export function ogTree(card: OgCard): El {
  const rtl = card.lang === "ar";
  const text = {
    display: "flex",
    justifyContent: rtl ? "flex-end" : "flex-start",
    textAlign: rtl ? "right" : "left",
  } as const;
  return el(
    "div",
    {
      width: OG_WIDTH,
      height: OG_HEIGHT,
      boxSizing: "border-box",
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      padding: 72,
      color: "#f8fafc",
      backgroundColor: "#0f172a",
      backgroundImage: "linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0f766e 140%)",
      fontFamily: OG_FONT_LATIN,
    },
    [
      el(
        "div",
        { display: "flex", alignItems: "center", justifyContent: rtl ? "flex-end" : "flex-start" },
        [
          el(
            "div",
            { ...text, fontSize: 40, fontWeight: 700, letterSpacing: 4, color: "#5eead4" },
            "USAM",
          ),
        ],
      ),
      el("div", { display: "flex", flexDirection: "column" }, [
        el(
          "div",
          { ...text, fontSize: 30, color: "#5eead4", marginBottom: 20 },
          clip(card.label, 40),
        ),
        el(
          "div",
          {
            ...text,
            fontSize: 68,
            fontWeight: 700,
            lineHeight: 1.25,
          },
          clip(card.title, TITLE_MAX),
        ),
        el(
          "div",
          {
            ...text,
            fontSize: 30,
            lineHeight: 1.5,
            marginTop: 28,
            color: "#cbd5e1",
          },
          clip(card.description, DESCRIPTION_MAX),
        ),
      ]),
    ],
  );
}

/** Render a card to PNG bytes. */
export async function renderOgPng(card: OgCard, fonts: OgFont[]): Promise<Uint8Array> {
  const [{ default: satori }, { Resvg }] = await Promise.all([
    import("satori"),
    import("@resvg/resvg-js"),
  ]);
  const svg = await satori(ogTree(card) as never, {
    width: OG_WIDTH,
    height: OG_HEIGHT,
    fonts: fonts.map((f) => ({
      name: f.name,
      data: f.data as never,
      weight: f.weight,
      style: f.style,
    })),
  });
  const png = new Resvg(svg, { fitTo: { mode: "width", value: OG_WIDTH } }).render().asPng();
  return new Uint8Array(png);
}

// ── Disk cache ───────────────────────────────────────────────────────────────────────────────

export type OgCacheOptions = {
  dir: string;
  /** Total size of the folder; the oldest written files go first (shortcut: oldest-first, not least-recently-used) when a write would pass it. */
  maxBytes: number;
  /** A file older than this is treated as missing, so edited profiles refresh. */
  ttlMs: number;
};

export const ogCacheKey = (kind: string, ident: string, lang: OgLang) =>
  createHash("sha256").update(`${kind}\n${ident}\n${lang}`).digest("hex").slice(0, 40);

export async function readOgCache(
  opts: OgCacheOptions,
  key: string,
  now = Date.now(),
): Promise<Uint8Array | null> {
  const file = join(opts.dir, `${key}.png`);
  try {
    const info = await stat(file);
    if (now - info.mtimeMs > opts.ttlMs) return null;
    return new Uint8Array(await readFile(file));
  } catch {
    return null;
  }
}

/** Delete the oldest PNGs until the folder holds at most `maxBytes`. Returns bytes left. */
export async function pruneOgCache(dir: string, maxBytes: number): Promise<number> {
  let names: string[];
  try {
    names = (await readdir(dir)).filter((n) => n.endsWith(".png"));
  } catch {
    return 0;
  }
  const files: { file: string; size: number; at: number }[] = [];
  for (const name of names) {
    try {
      const info = await stat(join(dir, name));
      files.push({ file: join(dir, name), size: info.size, at: info.mtimeMs });
    } catch {
      /* removed by another process */
    }
  }
  let total = files.reduce((sum, f) => sum + f.size, 0);
  files.sort((a, b) => a.at - b.at);
  for (const f of files) {
    if (total <= maxBytes) break;
    try {
      await unlink(f.file);
      total -= f.size;
    } catch {
      /* already gone */
    }
  }
  return total;
}

/** Write atomically (temp file, then rename) and keep the folder under the size cap. */
export async function writeOgCache(
  opts: OgCacheOptions,
  key: string,
  png: Uint8Array,
): Promise<void> {
  if (png.byteLength > opts.maxBytes) return;
  try {
    await mkdir(opts.dir, { recursive: true });
    const tmp = join(opts.dir, `${key}.${process.pid}.${Date.now()}.tmp`);
    await writeFile(tmp, png);
    await rename(tmp, join(opts.dir, `${key}.png`));
    await pruneOgCache(opts.dir, opts.maxBytes);
  } catch {
    /* a full or read-only disk must not break the page: the image is simply not cached */
  }
}

/**
 * Cache-or-render with one render per key at a time (a burst of crawlers asking for the same
 * image shares one promise).
 */
const inflight = new Map<string, Promise<Uint8Array>>();

export async function cachedOgPng(
  opts: OgCacheOptions,
  key: string,
  render: () => Promise<Uint8Array>,
): Promise<Uint8Array> {
  const hit = await readOgCache(opts, key);
  if (hit) return hit;
  const running = inflight.get(key);
  if (running) return running;
  const job = render()
    .then(async (png) => {
      await writeOgCache(opts, key, png);
      return png;
    })
    .finally(() => inflight.delete(key));
  inflight.set(key, job);
  return job;
}
