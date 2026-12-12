/**
 * Staff two-step verification setup (backend: apps/accounts, /auth/mfa/enrol/*).
 * The first enrolment needs a one-time code a superuser issues out of band.
 */
import { apiRequest } from "./api-client";

export type MfaCredentials = { email: string; password: string; enrolCode: string };

export type MfaEnrolStart = { secret: string; otpauthUri: string };
export type MfaEnrolConfirm = { recoveryCodes: string[] };

export const staffMfaService = {
  start: (payload: MfaCredentials) =>
    apiRequest<MfaEnrolStart>("/auth/mfa/enrol/start", { method: "POST", body: payload }),
  confirm: (payload: MfaCredentials & { code: string }) =>
    apiRequest<MfaEnrolConfirm>("/auth/mfa/enrol/confirm", { method: "POST", body: payload }),
};

/** The stable machine code the backend puts in `errors.code[0]` (for example `mfa_required`). */
export function mfaErrorCode(
  fieldErrors: Record<string, string[]> | null | undefined,
): string | null {
  return fieldErrors?.["code"]?.[0] ?? null;
}

/** Split a secret into groups of four for reading aloud or typing into an authenticator app. */
export function groupSecret(secret: string): string {
  return secret
    .replace(/\s+/g, "")
    .replace(/(.{4})/g, "$1 ")
    .trim();
}
