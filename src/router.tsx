import { currentLocale, loadArabic } from "@/i18n/locale";
import { createRouter } from "@tanstack/react-router";
import { RouteErrorBoundary } from "@/components/states/route-error";
import { PageSkeleton } from "@/components/states/state-views";
import { createQueryClient } from "@/lib/query-client";
import { initSentry } from "@/lib/sentry";

import { routeTree } from "./routeTree.gen";

export const getRouter = () => {
  // Browser only, and only when VITE_SENTRY_DSN was set at build time.
  void initSentry().catch(() => undefined);
  const queryClient = createQueryClient();

  const router = createRouter({
    routeTree,
    context: { queryClient },
    scrollRestoration: true,
    defaultPreloadStaleTime: 0,
    // Arabic text must be there before React hydrates, or the first render would be English.
    dehydrate: () => ({}),
    hydrate: async () => {
      if (currentLocale() === "ar") await loadArabic(window.location.pathname);
    },
    defaultErrorComponent: RouteErrorBoundary,
    defaultPendingComponent: PageSkeleton,
  });

  return router;
};
