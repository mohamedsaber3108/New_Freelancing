/**
 * Policy re-acceptance interstitial (specs 11 §8/§23, 11C §7).
 *
 * When the backend's current PUBLISHED Terms version is marked `reacceptanceRequired` and the
 * signed-in user has NOT accepted that exact version, this shows a dedicated, blocking dialog:
 *   - a material-change summary (from the version's `changeSummary`),
 *   - a link to the full policy,
 *   - an explicit "Accept" action that records an authoritative backend acceptance.
 *
 * It NEVER auto-accepts. It is best-effort / offline-safe: if the backend is unreachable (dev /
 * mock mode) it simply does not show, so it can never wrongly block the app.
 *
 * Mounted once at the app root (alongside the cookie banner).
 */
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useSession } from "@/hooks/use-session";
import { useI18n } from "@/i18n/provider";
import { legalService, type ServerPolicyVersion } from "@/services/legal";

export function PolicyReacceptance() {
  const { tr } = useI18n();
  const { isAuthenticated } = useSession();
  const [version, setVersion] = useState<ServerPolicyVersion | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const checkedRef = useRef(false);

  useEffect(() => {
    if (!isAuthenticated) {
      checkedRef.current = false;
      setVersion(null);
      return;
    }
    if (checkedRef.current) return;
    checkedRef.current = true;
    void legalService.needsReacceptance("terms_of_service").then(setVersion);
  }, [isAuthenticated]);

  const accept = async () => {
    setSubmitting(true);
    try {
      await legalService.accept({ policyType: "terms_of_service", method: "interstitial" });
      setVersion(null);
    } catch {
      // Leave the dialog open on failure so the user can retry; never silently auto-accept.
    } finally {
      setSubmitting(false);
    }
  };

  if (!version) return null;

  return (
    <Dialog open onOpenChange={() => undefined}>
      {/* No close affordance: acceptance is required to continue using governed features. */}
      <DialogContent className="max-w-lg [&>button]:hidden">
        <DialogHeader>
          <DialogTitle>{tr("We've updated our Terms of Service")}</DialogTitle>
          <DialogDescription>
            {tr(
              "Please review the changes and accept the new version to continue using the features covered by these Terms.",
            )}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 py-2">
          <div className="rounded-lg border border-border p-4 text-sm">
            <p className="font-medium">
              {tr("Version")} {version.semanticVersion}
              {version.effectiveAt ? (
                <span className="text-muted-foreground">
                  {" · "}
                  {tr("Effective date")}: {version.effectiveAt.slice(0, 10)}
                </span>
              ) : null}
            </p>
            {version.body ? (
              <p className="mt-2 text-muted-foreground">{tr(version.body)}</p>
            ) : null}
          </div>
          <a
            href="/legal/terms"
            target="_blank"
            rel="noopener noreferrer"
            className="focus-ring inline-block rounded text-sm font-medium text-primary underline-offset-4 hover:underline"
          >
            {tr("Read the full Terms of Service")}
          </a>
        </div>

        <DialogFooter>
          <Button onClick={() => void accept()} disabled={submitting}>
            {tr("Accept and continue")}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
