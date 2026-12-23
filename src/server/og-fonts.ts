/**
 * Fonts for the generated Open Graph image. Readex Pro (SIL OFL 1.1, licence in
 * ./og-fonts/OFL.txt) covers Arabic and Latin. The four files (about 80 KB) are copies of the
 * @fontsource/readex-pro woff files, bundled into the server build as data URLs so the running
 * server reads nothing from disk. satori cannot read woff2, so these are woff.
 */
import arabic400 from "./og-fonts/readex-pro-arabic-400-normal.woff?inline";
import arabic700 from "./og-fonts/readex-pro-arabic-700-normal.woff?inline";
import latin400 from "./og-fonts/readex-pro-latin-400-normal.woff?inline";
import latin700 from "./og-fonts/readex-pro-latin-700-normal.woff?inline";
import { OG_FONT_ARABIC, OG_FONT_LATIN, type OgFont } from "./og-image";

const decode = (dataUrl: string): Uint8Array => {
  const base64 = dataUrl.slice(dataUrl.indexOf(",") + 1);
  return new Uint8Array(Buffer.from(base64, "base64"));
};

let fonts: OgFont[] | null = null;

/** Latin and Arabic under two names: satori falls back to the other font for a missing glyph. */
export function ogFonts(): OgFont[] {
  fonts ??= [
    { name: OG_FONT_LATIN, data: decode(latin400), weight: 400, style: "normal" },
    { name: OG_FONT_LATIN, data: decode(latin700), weight: 700, style: "normal" },
    { name: OG_FONT_ARABIC, data: decode(arabic400), weight: 400, style: "normal" },
    { name: OG_FONT_ARABIC, data: decode(arabic700), weight: 700, style: "normal" },
  ];
  return fonts;
}
