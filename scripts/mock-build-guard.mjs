// Build-time guard: a production build must use the real backend, never the mock adapter.
// Same rule as src/services/api-client.ts: real API when VITE_USE_REAL_API=true or VITE_API_URL is set.
// Used by vite.config.ts. Dev (`vite dev`) and `--mode development` builds are not affected.

export function mockBuildProblem({ mode, env }) {
  if (mode !== "production") return null;
  const real = env.VITE_USE_REAL_API === "true" || (env.VITE_API_URL ?? "") !== "";
  if (real) return null;
  return (
    "Refusing to build for production with the mock adapter: the site would show fake data. " +
    "Set VITE_USE_REAL_API=true (same-origin /api/v1) or VITE_API_URL=<backend origin> for this build. " +
    "For a demo build use `npm run build:dev`."
  );
}

export function mockBuildGuardPlugin(loadEnv) {
  return {
    name: "usam-no-mock-in-production",
    config(_config, { command, mode }) {
      if (command !== "build") return;
      const problem = mockBuildProblem({ mode, env: loadEnv(mode, process.cwd(), "VITE_") });
      if (problem) throw new Error(problem);
    },
  };
}
