/**
 * Stand-in for @resvg/resvg-js in builds that do not target Node (the default cloudflare-module
 * preset cannot load a native addon). vite.config.ts aliases the package to this file there, so
 * the build succeeds and /og/* answers 503; the page head then still points at the card URL, and
 * the production image (NITRO_PRESET=node-server, Dockerfile.frontend) has the real renderer.
 */
export class Resvg {
  constructor() {
    throw new Error("PNG rendering needs the node-server build (NITRO_PRESET=node-server)");
  }

  render(): { asPng(): Uint8Array } {
    throw new Error("unreachable");
  }
}
