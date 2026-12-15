import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import { aiRunService, type AiRun } from "@/services/ai";

/** Gap before poll number `attempt` (0, 1, 2, ...): 500 ms, then growing, never above 2 s. */
export function aiPollDelay(attempt: number): number {
  return Math.min(Math.round(500 * 1.5 ** attempt), 2000);
}

/** Give up after 20 s; the baseline stays on screen. */
export const AI_POLL_LIMIT_MS = 20_000;

/**
 * Follow one AI run. `runId` null means no model was queued, so nothing is fetched.
 * `settled` is true when the run finished, failed, or took longer than 20 s.
 * `refined` is set only when the answer is AI text (so the disclosure badge applies).
 */
export function useAiRun<T>(runId: string | null | undefined) {
  const started = useRef(Date.now());
  const [expired, setExpired] = useState(false);

  useEffect(() => {
    started.current = Date.now();
    setExpired(false);
    if (!runId) return undefined;
    const timer = setTimeout(() => setExpired(true), AI_POLL_LIMIT_MS);
    return () => clearTimeout(timer);
  }, [runId]);

  const query = useQuery({
    queryKey: ["ai", "run", runId],
    enabled: Boolean(runId),
    queryFn: () => aiRunService.get<T>(runId as string),
    refetchInterval: (q) => {
      const run = q.state.data as AiRun<T> | undefined;
      if (run && run.status !== "queued") return false;
      if (Date.now() - started.current > AI_POLL_LIMIT_MS) return false;
      return aiPollDelay(q.state.dataUpdateCount);
    },
    refetchOnWindowFocus: false,
    retry: 1,
  });

  const run = query.data;
  const settled = !runId || query.isError || (run !== undefined && run.status !== "queued") || expired;
  const refined = run && run.status === "done" && run.disclosure ? run.refined : null;
  return { run, refined, baseline: run?.baseline, settled, isPending: Boolean(runId) && !settled };
}
