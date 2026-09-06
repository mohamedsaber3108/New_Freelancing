import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { Permission, Role, User } from "@/types";

export type SessionStatus = "loading" | "authenticated" | "unauthenticated" | "expired";

type AuthState = {
  status: SessionStatus;
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  setSession: (payload: { user: User; accessToken: string; refreshToken: string }) => void;
  setStatus: (status: SessionStatus) => void;
  switchRole: (role: Role) => void;
  signOut: () => void;
  hasPermission: (permission: Permission) => boolean;
  hasAnyPermission: (permissions: Permission[]) => boolean;
  hasRole: (role: Role) => boolean;
};

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      status: "unauthenticated",
      user: null,
      accessToken: null,
      refreshToken: null,
      setSession: ({ user, accessToken, refreshToken }) =>
        set({ user, accessToken, refreshToken, status: "authenticated" }),
      setStatus: (status) => set({ status }),
      switchRole: (role) => {
        const user = get().user;
        if (!user) return;
        set({ user: { ...user, role } });
      },
      signOut: () =>
        set({ user: null, accessToken: null, refreshToken: null, status: "unauthenticated" }),
      hasPermission: (permission) => Boolean(get().user?.permissions.includes(permission)),
      hasAnyPermission: (permissions) =>
        permissions.some((p) => Boolean(get().user?.permissions.includes(p))),
      hasRole: (role) => get().user?.role === role,
    }),
    { name: "platform-auth" },
  ),
);
