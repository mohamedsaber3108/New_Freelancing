import { useRouter } from "@tanstack/react-router";
import { useCallback } from "react";

import { useAuthStore } from "@/stores/auth-store";

/**
 * Contract, checkout and funding need a signed-in user. Call the returned function before the
 * request: when it returns false the user is already on their way to `/login?redirect=<this page>`
 * (login sends them back), so the caller must not send the request.
 */
export function useRequireLogin() {
  const router = useRouter();
  const status = useAuthStore((s) => s.status);

  return useCallback((): boolean => {
    if (status === "authenticated") return true;
    const here = `${window.location.pathname}${window.location.search}`;
    void router.navigate({ href: `/login?redirect=${encodeURIComponent(here)}` });
    return false;
  }, [router, status]);
}
