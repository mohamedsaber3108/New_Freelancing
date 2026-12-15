/**
 * The staff decision and reason on each of the user's verification cases (Spec 09 task 4).
 * A person at USAM decides every case; no outside identity provider is used.
 */
import { useQuery } from "@tanstack/react-query";

import { Panel } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { trustService } from "@/services/trust";

const TIER_LABEL: Record<string, string> = {
  basic: "Basic",
  identity: "Identity",
  business: "Business",
  professional: "Professional",
  advanced: "Advanced",
};

export function VerificationDecisions() {
  const { tr, formatDate } = useI18n();
  const query = useQuery({
    queryKey: ["trust", "verification-status"],
    queryFn: trustService.verificationStatus,
    enabled: !IS_MOCK_TRANSPORT,
  });
  const rows = (query.data?.results ?? []).filter((r) => r.reason);
  if (IS_MOCK_TRANSPORT || !rows.length) return null;
  return (
    <Panel className="space-y-2" aria-labelledby="verification-decisions">
      <h2 id="verification-decisions" className="font-semibold">
        {tr("Decisions from the USAM team")}
      </h2>
      <p className="text-sm text-muted-foreground">
        {tr("A person on the USAM team checks every document you send and writes the reason here.")}
      </p>
      <ul className="space-y-2 text-sm">
        {rows.map((r) => (
          <li key={r.tier}>
            <span className="font-medium">{tr(TIER_LABEL[r.tier] ?? r.tier)}</span>
            {r.decidedAt ? (
              <>
                {" "}
                · <bdi>{formatDate(r.decidedAt)}</bdi>
              </>
            ) : null}
            <p>
              <bdi dir="auto">{r.reason}</bdi>
            </p>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
