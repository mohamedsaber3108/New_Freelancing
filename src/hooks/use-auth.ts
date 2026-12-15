import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useCallback, useState } from "react";

import { sanitizeRedirect } from "@/lib/safe-redirect";
import { toApiError } from "@/services/api-client";
import {
  accountService,
  authService,
  engagementService,
  identityService,
  onboardingService,
  securityService,
} from "@/services";
import { useAuthStore } from "@/stores/auth-store";
import { useEngagementStore } from "@/stores/engagement-store";
import type { ApiError } from "@/types";
import type { Intent, ProfileVisibility, Session } from "@/types/auth";


/** Turns a thrown ApiError into field errors + a form-level error. */
export function useServerErrors() {
  const [error, setError] = useState<ApiError | null>(null);
  const capture = useCallback((raw: unknown) => setError(toApiError(raw)), []);
  const reset = useCallback(() => setError(null), []);
  return { error, fieldErrors: error?.fieldErrors ?? null, capture, reset };
}

/**
 * Post-auth navigation. Honors a validated internal `redirect` return-URL (set by the Master
 * Ecosystem deep links, e.g. `/login?redirect=/client/projects`) once the user is eligible:
 * email verified + onboarding complete. Otherwise the verification/onboarding gates take
 * precedence, and the intended destination is carried forward so the user still lands there.
 */
function useAfterAuth() {
  const startSession = useAuthStore((s) => s.startSession);
  const navigate = useNavigate();
  return useCallback(
    (session: Session) => {
      startSession(session);
      // An intake started while logged out becomes this account's (Spec 11). One try: an
      // expired or taken key is dropped, and nothing on screen depends on the answer.
      const { claimKey, setClaimKey } = useEngagementStore.getState();
      if (claimKey) {
        setClaimKey(null);
        void engagementService.claim(claimKey).catch(() => undefined);
      }

      // Read the return-URL from the current location's search string, validated to be
      // an internal, same-origin path (open-redirect safe).
      const rawRedirect =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("redirect")
          : null;
      const safeRedirect = sanitizeRedirect(rawRedirect);

      const redirectSearch = safeRedirect ? { redirect: safeRedirect } : {};
      if (!session.emailVerified) {
        // Preserve the destination through verification.
        void navigate({ to: "/verify-email/sent", search: redirectSearch });
        return;
      }
      if (!session.onboardingComplete) {
        void navigate({ to: "/onboarding", search: redirectSearch });
        return;
      }
      // Eligible: land on the intended destination, else the workspace.
      // `safeRedirect` is a validated internal path; navigate by href so a path+query is honored.
      if (safeRedirect) {
        window.location.assign(safeRedirect);
        return;
      }
      void navigate({ to: "/workspace" });
    },
    [navigate, startSession],
  );
}

export function useLogin() {
  const afterAuth = useAfterAuth();
  return useMutation({ mutationFn: authService.login, onSuccess: afterAuth });
}

export function useRegister() {
  const afterAuth = useAfterAuth();
  return useMutation({ mutationFn: authService.register, onSuccess: afterAuth });
}

export function useGoogleSignIn() {
  const afterAuth = useAfterAuth();
  return useMutation({
    mutationFn: (payload: { intent?: Intent } = {}) => authService.google(payload),
    onSuccess: afterAuth,
  });
}

export const useForgotPassword = () => useMutation({ mutationFn: authService.forgotPassword });
export const useResetPassword = () => useMutation({ mutationFn: authService.resetPassword });
export const useResendVerification = () =>
  useMutation({ mutationFn: authService.resendVerification });

export function useVerifyEmail() {
  const markEmailVerified = useAuthStore((s) => s.markEmailVerified);
  return useMutation({
    mutationFn: authService.verifyEmail,
    onSuccess: (data) => {
      if (data.state === "verified" || data.state === "already_verified") markEmailVerified();
    },
  });
}

export function useSubmitOnboarding() {
  const completeOnboarding = useAuthStore((s) => s.completeOnboarding);
  return useMutation({
    mutationFn: onboardingService.submit,
    onSuccess: () => completeOnboarding(),
  });
}

export const useProfileCompleteness = () =>
  useQuery({
    queryKey: ["profile-completeness"],
    queryFn: () => onboardingService.completeness(),
  });

export const useVerifications = () =>
  useQuery({ queryKey: ["verifications"], queryFn: () => identityService.list() });

export function useSubmitVerification() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: identityService.submit,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["verifications"] }),
  });
}

export const useSecurityOverview = () =>
  useQuery({ queryKey: ["security"], queryFn: () => securityService.overview() });

export const useChangePassword = () => useMutation({ mutationFn: securityService.changePassword });

export function useRevokeSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: securityService.revokeSession,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["security"] }),
  });
}

export function useSignOutAllDevices() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: securityService.signOutAll,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["security"] }),
  });
}

export const useVisibility = () =>
  useQuery({ queryKey: ["visibility"], queryFn: () => accountService.visibility() });

export function useSetVisibility() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (visibility: ProfileVisibility) => accountService.setVisibility({ visibility }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["visibility"] }),
  });
}

export const useDeletionState = () =>
  useQuery({ queryKey: ["deletion"], queryFn: () => accountService.deletionState() });

export const useRequestDeletion = () => useMutation({ mutationFn: accountService.requestDeletion });
