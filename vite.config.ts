// @lovable.dev/vite-tanstack-config already includes the following — do NOT add them manually
// or the app will break with duplicate plugins:
//   - TanStack devtools (dev-only, first), tanstackStart, viteReact, tailwindcss, tsConfigPaths,
//     nitro (build-only using cloudflare as a default target), VITE_* env injection, @ path alias,
//     React/TanStack dedupe, error logger plugins, and sandbox detection (port/host/strictPort).
// You can pass additional config via defineConfig({ vite: { ... }, etc... }) if needed.
import { defineConfig } from "@lovable.dev/vite-tanstack-config";
import { execSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { loadEnv } from "vite";

// @ts-expect-error plain .mjs helper, no type declarations
import { mockBuildGuardPlugin } from "./scripts/mock-build-guard.mjs";

/** The release name for browser error reports: the build's git sha. */
function gitSha(): string {
  if (process.env["VITE_GIT_SHA"]) return process.env["VITE_GIT_SHA"];
  if (process.env["GIT_SHA"]) return process.env["GIT_SHA"];
  try {
    return execSync("git rev-parse HEAD", { stdio: ["ignore", "pipe", "ignore"] })
      .toString()
      .trim();
  } catch {
    return "unknown";
  }
}

/** True for `vite dev` (runs in Node) and for a build with a node preset. */
function isNodeServerBuild(): boolean {
  if (!process.argv.includes("build")) return true;
  const preset = process.env["NITRO_PRESET"] ?? process.env["SERVER_PRESET"] ?? "";
  return preset.startsWith("node");
}

export default defineConfig({
  tanstackStart: {
    // Redirect TanStack Start's bundled server entry to src/server.ts (our SSR error wrapper).
    // nitro/vite builds from this
    server: { entry: "server" },
  },
  // A production build without the real-API setting fails here (see scripts/mock-build-guard.mjs).
  vite: {
    plugins: [mockBuildGuardPlugin(loadEnv)],
    // The Open Graph card renderer (@resvg/resvg-js) is a native Node addon. Only the node-server
    // build (Docker, Lighthouse CI) can load it; other targets get a stub that makes /og/* 503.
    ...(isNodeServerBuild()
      ? {}
      : {
          resolve: {
            alias: {
              "@resvg/resvg-js": fileURLToPath(
                new URL("./src/server/resvg-unavailable.ts", import.meta.url),
              ),
            },
          },
        }),
    define: { "import.meta.env.VITE_GIT_SHA": JSON.stringify(gitSha()) },
  },
});
