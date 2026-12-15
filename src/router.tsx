import { createRouter } from "@tanstack/react-router";
import { RouteErrorBoundary } from "@/components/states/route-error";
import { PageSkeleton } from "@/components/states/state-views";
import { createQueryClient } from "@/lib/query-client";

import { routeTree } from "./routeTree.gen";

export const getRouter = () => {
  const queryClient = createQueryClient();

  const router = createRouter({
    routeTree,
    context: { queryClient },
    scrollRestoration: true,
    defaultPreloadStaleTime: 0,
    defaultErrorComponent: RouteErrorBoundary,
    defaultPendingComponent: PageSkeleton,
  });

  return router;
};
