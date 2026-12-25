import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Outlet,
  Link,
  createRootRouteWithContext,
  useRouter,
  HeadContent,
  Scripts,
} from "@tanstack/react-router";
import { useEffect, useRef, type ReactNode } from "react";

import appCss from "../styles.css?url";
import interTight400 from "@fontsource/inter-tight/files/inter-tight-latin-400-normal.woff2?url";
import interTight600 from "@fontsource/inter-tight/files/inter-tight-latin-600-normal.woff2?url";
import { SITE_URL } from "@/components/marketing/page-kit";
import {
  organizationJsonLd,
  serializeJsonLd,
  websiteJsonLd,
} from "@/components/seo/json-ld";
import { reportLovableError } from "../lib/lovable-error-reporting";
import { consentDecidedScript } from "../lib/consent/consent-decided-script";
import { CONSENT_VERSION } from "../lib/consent/consent-store";
import { AppProviders } from "../app/providers";
import { StepUpDialog } from "@/features/auth/step-up-dialog";
import { OfflineBanner } from "../components/states/state-views";
import { currentLocale, headText, loadArabic } from "@/i18n/locale";
import { useI18n } from "@/i18n/provider";
import { SessionGate } from "@/components/states/session-gate";
import { CommandPalette } from "../components/navigation/command-palette";

function NotFoundComponent() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="max-w-md text-center">
        <h1 className="text-7xl font-bold text-foreground">404</h1>
        <h2 className="mt-4 text-xl font-semibold text-foreground">Page not found</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          The page you're looking for doesn't exist or has been moved.
        </p>
        <div className="mt-6">
          <Link
            to="/"
            className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            Go home
          </Link>
        </div>
      </div>
    </div>
  );
}

function ErrorComponent({ error, reset }: { error: Error; reset: () => void }) {
  console.error(error);
  const router = useRouter();
  useEffect(() => {
    reportLovableError(error, { boundary: "tanstack_root_error_component" });
  }, [error]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="max-w-md text-center">
        <h1 className="text-xl font-semibold tracking-tight text-foreground">
          This page didn't load
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Something went wrong on our end. You can try refreshing or head back home.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <button
            onClick={() => {
              router.invalidate();
              reset();
            }}
            className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            Try again
          </button>
          <a
            href="/"
            className="inline-flex items-center justify-center rounded-md border border-input bg-background px-4 py-2 text-sm font-medium text-foreground transition-colors hover:bg-accent"
          >
            Go home
          </a>
        </div>
      </div>
    </div>
  );
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  beforeLoad: async ({ location }) => {
    if (currentLocale() === "ar") await loadArabic(location.pathname);
  },
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1" },
      { title: headText("USAM — AI talent, services and verified outcomes") },
      {
        name: "description",
        content: headText("Problem-first AI platform for talent, services, solutions and verified outcomes."),
      },

      { property: "og:title", content: "USAM" },
      { property: "og:description", content: headText("Problem-first AI platform for verified outcomes.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [
      {
        rel: "stylesheet",
        href: appCss,
      },
      // Body and heading weights load with the stylesheet instead of after it, so text is set in
      // the web font at first paint and does not reflow (CLS) when it arrives. Same files as the
      // @font-face rules in styles.css.
      { rel: "preload", href: interTight400, as: "font", type: "font/woff2", crossOrigin: "anonymous" },
      { rel: "preload", href: interTight600, as: "font", type: "font/woff2", crossOrigin: "anonymous" },
      { rel: "icon", href: "/favicon.png", type: "image/png" },
    ],
    // Site-wide structured data: who runs the site and what the site is.
    scripts: [
      // Runs before the body is parsed: marks <html> when a current cookie decision is stored, so
      // the server-rendered banner never flashes for a visitor who already chose.
      { children: consentDecidedScript(CONSENT_VERSION) },
      {
        type: "application/ld+json",
        children: serializeJsonLd(
          organizationJsonLd({ siteUrl: SITE_URL, name: "USAM", logoPath: "/favicon.png" }),
        ),
      },
      {
        type: "application/ld+json",
        children: serializeJsonLd(
          websiteJsonLd({ siteUrl: SITE_URL, name: "USAM", languages: ["en", "ar"] }),
        ),
      },
    ],
  }),
  shellComponent: RootShell,
  component: RootComponent,
  notFoundComponent: NotFoundComponent,
  errorComponent: ErrorComponent,
});

function RootShell({ children }: { children: ReactNode }) {
  const locale = currentLocale();
  return (
    <html lang={locale} dir={locale === "ar" ? "rtl" : "ltr"}>
      <head>
        <HeadContent />
      </head>
      <body>
        {children}
        <Scripts />
      </body>
    </html>
  );
}

/** Titles are made when a route loads, so a language switch has to make them again. */
function HeadLanguage() {
  const router = useRouter();
  const { locale } = useI18n();
  const shown = useRef(locale);
  useEffect(() => {
    if (shown.current === locale) return;
    shown.current = locale;
    void router.invalidate();
  }, [locale, router]);
  return null;
}

function RootComponent() {
  const { queryClient } = Route.useRouteContext();

  return (
    <QueryClientProvider client={queryClient}>
      <AppProviders>
        <OfflineBanner />
        <CommandPalette />
        <StepUpDialog />
        {/* Required: nested routes render here. Removing <Outlet /> breaks all child routes. */}
        <HeadLanguage />
        <SessionGate>
          <Outlet />
        </SessionGate>
      </AppProviders>
    </QueryClientProvider>
  );
}
