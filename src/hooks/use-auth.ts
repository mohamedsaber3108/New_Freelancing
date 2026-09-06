import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useCallback, useState } from "react";

import { toApiError } from "@/services/api-client";
import {
  accountService,
  authService,
  identityService,
  onboardingService,
  securityService,
} from "@/services";
import { useAuthStore } from "@/stores/auth-store";
import type { ApiError } from "@/types";
import type { Intent, ProfileVisibility, Session } from "@/types/auth";

const noRetry = { retry: false as const };

/** Turns a thrown ApiError into field errors + a form-level error. */
export function useServerErrors() {
  const [error, setError] = useState<ApiError | null>(null);
  const capture = useCallback((raw: unknown) => setError(toApiError(raw)), []);
  const reset = useCallback(() => setError(null), []);
  return { error, fieldErrors: error?.fieldErrors ?? null, capture, reset };
}

function useAfterAuth() {
  const startSession = useAuthStore((s) => s.startSession);
  const navigate = useNavigate();
  return useCallback(
    (session: Session) => {
      startSession(session);
      if (!session.emailVerified) {
        void navigate({ to: "/verify-email/sent" });
        return;
      }
      void navigate({ to: session.onboardingComplete ? "/workspace" : "/onboarding" });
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
    ...noRetry,
  });

export const useVerifications = () =>
  useQuery({ queryKey: ["verifications"], queryFn: () => identityService.list(), ...noRetry });

export function useSubmitVerification() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: identityService.submit,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["verifications"] }),
  });
}

export const useSecurityOverview = () =>
  useQuery({ queryKey: ["security"], queryFn: () => securityService.overview(), ...noRetry });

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
  useQuery({ queryKey: ["visibility"], queryFn: () => accountService.visibility(), ...noRetry });

export function useSetVisibility() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (visibility: ProfileVisibility) => accountService.setVisibility({ visibility }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["visibility"] }),
  });
}

export const useDeletionState = () =>
  useQuery({ queryKey: ["deletion"], queryFn: () => accountService.deletionState(), ...noRetry });

export const useRequestDeletion = () => useMutation({ mutationFn: accountService.requestDeletion });
