/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "true" builds against the real API (same origin /api/v1). Read as a dotted name so the bundler can fold it. */
  readonly VITE_USE_REAL_API?: string;
  /** Backend origin for a real-API build. */
  readonly VITE_API_URL?: string;
}
