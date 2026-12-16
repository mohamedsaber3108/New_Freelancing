/** Referral screen (spec 15 task 5): the user's code and link, and how many people used it. */
import { useQuery } from "@tanstack/react-query";
import { Copy } from "lucide-react";
import { toast } from "@/lib/toast";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { KeyValue } from "@/features/org/kit";
import { PlatformSurface } from "@/features/platform/surface";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { referralLink } from "@/lib/growth/referral-link";
import { growthService } from "@/services/growth";

export function ReferralPage() {
  const { tr, formatNumber } = useI18n();
  const query = useQuery({
    queryKey: ["growth", "referral-me"],
    queryFn: growthService.referralMe,
    enabled: !IS_MOCK_TRANSPORT,
  });
  const unavailable = (
    <EmptyState
      title={tr("Referrals are not available right now.")}
      body={tr("When the programme is on, your code and link appear here.")}
    />
  );

  return (
    <PlatformSurface
      title={tr("Invite people")}
      description={tr("Share your code. A reward is paid after the person you invite has their first milestone accepted.")}
    >
      {IS_MOCK_TRANSPORT ? (
        unavailable
      ) : (
        <AsyncState query={query} skeleton={<CardSkeleton rows={3} />}>
          {(data) =>
            !data.enabled ? (
              unavailable
            ) : (
              <div className="space-y-4">
                <Panel className="space-y-3">
                  <KeyValue
                    items={[
                      {
                        label: tr("Your referral code"),
                        value: (
                          <bdi dir="ltr" className="font-mono">
                            {data.code}
                          </bdi>
                        ),
                      },
                    ]}
                  />
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      void navigator.clipboard
                        .writeText(referralLink(window.location.origin, data.code))
                        .then(() => toast.success(tr("Link copied")))
                        .catch(() => toast.error(tr("Could not copy the link")));
                    }}
                  >
                    <Copy className="size-4" aria-hidden />
                    {tr("Copy link")}
                  </Button>
                </Panel>
                <Panel>
                  <KeyValue
                    items={[
                      { label: tr("People who joined with your code"), value: formatNumber(data.referred) },
                      { label: tr("Waiting for a first accepted milestone"), value: formatNumber(data.pending) },
                      { label: tr("Rewarded"), value: formatNumber(data.rewarded) },
                    ]}
                  />
                </Panel>
                <p className="text-xs text-muted-foreground">
                  {tr("Some referrals are checked by our team before a reward is paid.")}
                </p>
              </div>
            )
          }
        </AsyncState>
      )}
    </PlatformSurface>
  );
}
