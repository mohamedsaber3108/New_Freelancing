import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import { AI_POLL_LIMIT_MS, aiPollDelay } from "@/lib/ai-poll";
import { aiRunService, type AiRun } from "@/services/ai";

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
