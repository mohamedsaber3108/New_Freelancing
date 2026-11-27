/**
 * Step-up (re-enter password) and lockout helpers shared by the HTTP transport and the dialog.
 *
 * Backend contract (T5): a money action answers 403 `STEP_UP_REQUIRED` until the client sends
 * `X-Step-Up-Token`, which `POST /auth/step-up {password}` issues. Too many failed password
 * attempts answer 429 with a `Retry-After` header (seconds).
 */
import { usePreferencesStore } from "@/stores/preferences-store";

export const STEP_UP_HEADER = "X-Step-Up-Token";
const DEFAULT_LOCKOUT_MINUTES = 15;

type Lang = "en" | "ar";
const lang = (): Lang => (usePreferencesStore.getState().locale === "ar" ? "ar" : "en");

export const stepUpText = {
  en: {
    required: "Please confirm your password again to continue.",
    title: "Confirm your password",
    description: "This action moves money. Enter your password to continue.",
    password: "Password",
    confirm: "Confirm",
    cancel: "Cancel",
    checking: "Checking…",
    wrong: "Password is incorrect.",
  },
  ar: {
    required: "يرجى إعادة إدخال كلمة المرور للمتابعة.",
    title: "أكّد كلمة المرور",
    description: "هذا الإجراء يحرّك أموالًا. أدخل كلمة المرور للمتابعة.",
    password: "كلمة المرور",
    confirm: "تأكيد",
    cancel: "إلغاء",
    checking: "جارٍ التحقق…",
    wrong: "كلمة المرور غير صحيحة.",
  },
} as const;

export const stepUpRequiredMessage = () => stepUpText[lang()].required;

/** Bilingual "Too many attempts" text. `retryAfterSeconds` comes from the Retry-After header. */
export function lockoutMessage(retryAfterSeconds?: number | null): string {
  const minutes =
    retryAfterSeconds && retryAfterSeconds > 0
      ? Math.max(1, Math.ceil(retryAfterSeconds / 60))
      : DEFAULT_LOCKOUT_MINUTES;
  if (lang() === "ar") {
    const unit =
      minutes === 1 ? "دقيقة" : minutes === 2 ? "دقيقتين" : minutes <= 10 ? "دقائق" : "دقيقة";
    const amount = minutes === 1 || minutes === 2 ? unit : `${minutes} ${unit}`;
    return `محاولات كثيرة جدًا، حاول مرة أخرى بعد ${amount}.`;
  }
  return `Too many attempts, try again in ${minutes} ${minutes === 1 ? "minute" : "minutes"}.`;
}

/** Parses a Retry-After header given in seconds. HTTP-date values are ignored (default used). */
export function parseRetryAfter(value: string | null): number | undefined {
  if (!value) return undefined;
  const seconds = Number(value);
  return Number.isFinite(seconds) && seconds > 0 ? seconds : undefined;
}

/** Asks the user for the password and exchanges it for a token; null when cancelled. */
export type StepUpPrompt = (
  submit: (password: string) => Promise<string>,
) => Promise<string | null>;

let prompt: StepUpPrompt | null = null;
let pending: Promise<string | null> | null = null;

export function registerStepUpPrompt(next: StepUpPrompt | null): void {
  prompt = next;
}

/** One dialog at a time: parallel 403s share the same answer. Returns null when it cannot be asked. */
export function obtainStepUpToken(
  exchange: (password: string) => Promise<string>,
): Promise<string | null> {
  if (!prompt) return Promise.resolve(null);
  pending ??= prompt(exchange).finally(() => {
    pending = null;
  });
  return pending;
}
