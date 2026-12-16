/**
 * Enterprise capabilities that have no backend yet (Spec 11 req 5). The page says so plainly and
 * offers one real action: a support request, stored as a ticket the team answers. No toggles,
 * no sample settings, nothing that looks configured.
 */
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Panel, Text } from "@/design-system/primitives";
import { OrgShell } from "@/features/org/kit";
import { useOpenTicket } from "@/hooks/use-platform";
import { useI18n } from "@/i18n/provider";

export function OnRequestPage({
  title,
  description,
  topic,
}: {
  title: string;
  description: string;
  /** Short English label, used as the ticket subject. */
  topic: string;
}) {
  const { tr } = useI18n();
  const ticket = useOpenTicket();
  const [body, setBody] = useState("");
  return (
    <OrgShell persona="enterprise" title={tr(title)} description={tr(description)}>
      <Panel padding="lg" className="max-w-2xl space-y-4">
        <Badge variant="secondary">{tr("Available on request")}</Badge>
        <Text>
          {tr(
            "This is not switched on in USAM yet. We set it up with your team when you ask for it, so there is nothing to configure on this page.",
          )}
        </Text>
        {ticket.isSuccess ? (
          <p role="status" className="text-sm">
            {tr("Request sent. You can follow it in Support.")}
          </p>
        ) : (
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              ticket.mutate({
                subject: `Enterprise request: ${topic}`,
                category: "enterprise",
                priority: "normal",
                body: body.trim(),
              });
            }}
          >
            <div className="space-y-1">
              <Label htmlFor="on-request-body">{tr("What do you need?")}</Label>
              <Textarea
                id="on-request-body"
                rows={4}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder={tr(
                  "For example: your identity provider, number of users, and a date you need it by.",
                )}
              />
            </div>
            <Button type="submit" disabled={ticket.isPending || body.trim().length < 10}>
              {tr("Request this")}
            </Button>
            {ticket.isError ? (
              <p role="alert" className="text-sm text-destructive">
                {tr("Could not send. Try again.")}
              </p>
            ) : null}
          </form>
        )}
      </Panel>
    </OrgShell>
  );
}
