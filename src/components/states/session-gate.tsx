/**
 * The one guard for private pages. A signed-out visitor goes to /login and comes back to the same
 * page after it (the address is checked by `sanitizeRedirect` on the login page). /admin has its
 * own guard, because it also checks staff permissions.
 */
import { useLocation, useRouter } from "@tanstack/react-router";
import { useEffect, useState, type ReactNode } from "react";

import { useAuthStore } from "@/stores/auth-store";
import { isPrivatePath } from "@/lib/private-paths";

import { PageSkeleton } from "./state-views";

/** False until the browser has read the stored session, so server and first client HTML match. */
export function useSessionReady(): boolean {
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []);
  return ready;
}

export function SessionGate({ children }: { children: ReactNode }) {
  const router = useRouter();
  const ready = useSessionReady();
  const status = useAuthStore((s) => s.status);
  const location = useLocation();
  const isPrivate = isPrivatePath(location.pathname);
  const signedOut = ready && (status === "unauthenticated" || status === "expired");
  const target = location.href;

  useEffect(() => {
    // replace: the private page must not stay in history, or Back would bounce straight to login.
    if (isPrivate && signedOut) {
      void router.navigate({ href: `/login?redirect=${encodeURIComponent(target)}`, replace: true });
    }
  }, [isPrivate, signedOut, router, target]);

  if (isPrivate && (!ready || signedOut)) {
    return (
      <div className="mx-auto w-full max-w-7xl p-4 sm:p-6">
        <PageSkeleton />
      </div>
    );
  }
  return <>{children}</>;
}
