/**
 * Dalel engine runs (Spec 05). A request returns the deterministic answer at once. When a model is
 * enabled for the engine it also returns a run id; `getRun` reads the refined answer once it is
 * ready. With the default settings `ai.status` is "off" and there is nothing to poll.
 */
import { apiRequest } from "./api-client";

/** off: no model for this engine. anonymous: signed-out callers never get a model call. */
export type AiRunDescriptor = {
  status: "off" | "anonymous" | "queued" | "unavailable";
  runId: string | null;
};

export type AiRun<T = unknown> = {
  id: string;
  engine: string;
  status: "queued" | "done" | "failed";
  /** ok | cache | budget_exceeded | error | invalid_output | ... Only ok and cache are AI text. */
  aiStatus: string;
  refined: T | null;
  baseline: T;
  /** True when `refined` is AI text: the UI must say "Drafted with AI". */
  disclosure: boolean;
  updatedAt: string;
};

export const aiRunService = {
  run: <T>(engine: string, payload: Record<string, unknown>) =>
    apiRequest<{ engine: string; baseline: T; ai: AiRunDescriptor }>("/ai/runs", {
      method: "POST",
      body: { engine, payload },
    }),
  get: <T>(runId: string) => apiRequest<AiRun<T>>(`/ai/runs/${runId}`),
};
