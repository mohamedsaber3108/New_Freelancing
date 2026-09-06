import { useMutation } from "@tanstack/react-query";
import { useCallback } from "react";

import { sessionService } from "@/services";
import { useAuthStore } from "@/stores/auth-store";
import type { Permission, Role } from "@/types";

export function useSession() {
  const { status, user, setSession, signOut, switchRole } = useAuthStore();

  const signIn = useMutation({
    mutationFn: sessionService.signIn,
    onSuccess: (data) => setSession(data),
  });

  const can = useCallback(
    (permission: Permission) => Boolean(user?.permissions.includes(permission)),
    [user],
  );

  const canAny = useCallback(
    (permissions: Permission[]) => permissions.some((p) => Boolean(user?.permissions.includes(p))),
    [user],
  );

  const isRole = useCallback((role: Role) => user?.role === role, [user]);

  return {
    status,
    user,
    isAuthenticated: status === "authenticated" && Boolean(user),
    signIn,
    signOut,
    switchRole,
    can,
    canAny,
    isRole,
  };
}
