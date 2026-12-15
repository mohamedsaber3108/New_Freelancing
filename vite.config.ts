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

/**
 * Write .br and .gz next to every built asset; the node server sends the smallest one the browser
 * accepts (Accept-Encoding). Spec 14 task 7: the script budget is counted in bytes on the wire.
 * The config package types only `preset`, `output` and `cloudflare`, but it passes every nitro
 * option through, so the object is typed here instead of written inline.
 */
const nitroOptions: { preset?: string; compressPublicAssets: { gzip: boolean; brotli: boolean } } = {
  compressPublicAssets: { gzip: true, brotli: true },
};

/**
 * Browser chunk groups (spec 14 task 7). Left to itself the bundler split the router, React,
 * query and utility packages into dozens of sub-kilobyte chunks and gave most lucide icons a chunk
 * of their own; a public page loaded 45 to 80 scripts and every response adds its headers to the
 * bytes Lighthouse counts. Every page needs the "framework" packages, so they load as one file.
 * Icons used by at least 10 routes share one file; the rest stay with their routes.
 */
const FRAMEWORK =
  /node_modules[\\/](@tanstack[\\/](router-core|react-router|history|store|react-store|query-core|react-query|start-client-core|react-start-client)|react|react-dom|scheduler|use-sync-external-store|zustand|seroval|seroval-plugins|clsx|tailwind-merge|class-variance-authority|@radix-ui[\\/](react-primitive|react-context|react-slot|react-compose-refs|react-use-callback-ref|react-use-layout-effect))[\\/]/;

const clientChunks = {
  groups: [
    { name: "framework", test: FRAMEWORK, priority: 2 },
    { name: "icons", test: /node_modules[\\/]lucide-react[\\/]/, minShareCount: 10, priority: 1 },
  ],
};

export default defineConfig({
  nitro: nitroOptions,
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
    environments: { client: { build: { rolldownOptions: { output: { codeSplitting: clientChunks } } } } },
  },
});
