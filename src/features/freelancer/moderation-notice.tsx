import type { FreelancerService } from "@/types/freelancer";

/**
 * SV-01: tells the service owner, in Arabic and English, that the service is
 * "In review" or "Rejected: <reason>". The text comes from the API (labelEn/labelAr),
 * so it needs no entry in src/i18n/phrases.ts. Renders nothing for other states.
 */
export function ModerationNotice({ service }: { service: FreelancerService }) {
  const state = service.moderation?.state;
  if (!state) return null;
  const tone =
    state.key === "rejected"
      ? "border-destructive/40 bg-destructive/5"
      : "border-border bg-muted/40";
  return (
    <div role="status" className={`space-y-1 rounded-md border p-3 text-sm ${tone}`}>
      <p lang="en" dir="ltr">
        {state.labelEn}
      </p>
      <p lang="ar" dir="rtl">
        {state.labelAr}
      </p>
    </div>
  );
}
