/**
 * One place that turns an API error into a sentence for the user, in Arabic and English.
 *
 * Server text is not shown for failures the user did not cause (sign-in, permission, missing page,
 * outage): the user gets a short sentence with one next action. Validation and conflict answers keep
 * their text only when it is written in the user's language, because it says what to fix.
 */
import type { ApiError } from "@/types";
import { usePreferencesStore } from "@/stores/preferences-store";

type Code = ApiError["code"];

const TEXT: Record<"en" | "ar", Record<Exclude<Code, "rate_limit" | "step_up_required">, string>> = {
  en: {
    unauthorized: "Sign in to continue.",
    forbidden: "Your account cannot open this. Switch account or contact support.",
    not_found: "We could not find this. It may have been removed. Go back and try another.",
    offline: "There is no connection. Check your internet and try again.",
    server: "Something went wrong on our side. Try again in a minute.",
    validation: "Some details need a fix. Check them and try again.",
    conflict: "This changed since you opened it. Refresh the page and try again.",
  },
  ar: {
    unauthorized: "سجّل الدخول للمتابعة.",
    forbidden: "حسابك لا يستطيع فتح هذه الصفحة. بدّل الحساب أو تواصل مع الدعم.",
    not_found: "لم نجد هذا العنصر، وربما تم حذفه. ارجع وجرّب غيره.",
    offline: "لا يوجد اتصال. تأكد من الإنترنت وحاول مرة أخرى.",
    server: "حدث خطأ من جانبنا. حاول مرة أخرى بعد دقيقة.",
    validation: "بعض البيانات تحتاج إلى تصحيح. راجعها وحاول مرة أخرى.",
    conflict: "تغيّر هذا العنصر منذ فتحته. حدّث الصفحة وحاول مرة أخرى.",
  },
};

/** Framework texts that say nothing a user can act on. */
const GENERIC = /^(validation failed|invalid input\.?|bad request|conflict|request failed|internal server error)$/i;
const ARABIC = /[\u0600-\u06ff]/;

export function errorMessage(code: Code, serverMessage?: string | null, path = ""): string {
  const locale = usePreferencesStore.getState().locale === "ar" ? "ar" : "en";
  const known = TEXT[locale][code as keyof (typeof TEXT)["en"]] ?? TEXT[locale].server;
  const text = serverMessage?.trim() ?? "";
  // "Email or password is incorrect" is a 401 too, but on the sign-in form it is the useful answer.
  const actionable = code === "validation" || code === "conflict" || (code === "unauthorized" && path.startsWith("/auth/"));
  if (!actionable || !text || GENERIC.test(text)) return known;
  return ARABIC.test(text) === (locale === "ar") ? text : known;
}
