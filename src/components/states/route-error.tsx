import { useRouter } from "@tanstack/react-router";
import { useEffect } from "react";

import { ErrorState } from "@/components/states/state-views";
import { reportLovableError } from "@/lib/lovable-error-reporting";
import { captureRouteError } from "@/lib/sentry";

/**
 * Router `defaultErrorComponent`: shown inside the page frame when a route throws while rendering
 * or loading. Reports the error, then lets the user retry (reloads route data and re-renders).
 * The root route keeps its own full-page errorComponent as the last resort.
 */
export function RouteErrorBoundary({ error, reset }: { error: Error; reset: () => void }) {
  const router = useRouter();
  useEffect(() => {
    reportLovableError(error, { boundary: "tanstack_route_error_component" });
    captureRouteError(error, { boundary: "tanstack_route_error_component" });
  }, [error]);

  return (
    <div className="mx-auto w-full max-w-xl px-4 py-16">
      <ErrorState
        onRetry={() => {
          void router.invalidate();
          reset();
        }}
      />
    </div>
  );
}
