/** WhatsApp message opt-in in the notification settings (Spec 15 task 7, Spec 07 task 8). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Panel, Text } from "@/design-system/primitives";
import { marketingBody, showWhatsApp, validWhatsAppNumber } from "@/features/platform/whatsapp-optin-logic";
import { useNotificationPreferences, useSaveNotificationPreferences } from "@/hooks/use-platform";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { privacyService } from "@/services/legal";

const KEY = ["privacy", "marketing-preferences"] as const;

export function WhatsAppOptIn() {
  const { tr } = useI18n();
  const client = useQueryClient();
  const prefs = useQuery({ queryKey: KEY, queryFn: privacyService.getMarketingPreferences, enabled: !IS_MOCK_TRANSPORT });
  const write = useMutation({
    mutationFn: (whatsapp: boolean) => privacyService.setMarketingPreferences(marketingBody(prefs.data!, whatsapp)),
    onSuccess: (data) => client.setQueryData(KEY, data),
  });
  const notif = useNotificationPreferences();
  const saveNumber = useSaveNotificationPreferences();
  const [number, setNumber] = useState<string | null>(null);

  if (!showWhatsApp(prefs.data) || !prefs.data) return null;
  const shown = number ?? notif.data?.whatsappNumber ?? "";
  const numberOk = shown.trim() === "" || validWhatsAppNumber(shown);
  const error = write.error ?? saveNumber.error;

  return (
    <Panel className="space-y-3" data-testid="whatsapp-optin">
      <Text token="label">{tr("WhatsApp messages")}</Text>
      <label className="flex items-center justify-between gap-3 text-sm">
        <span className="text-muted-foreground">{tr("Send me offers and tips on WhatsApp. You can turn this off at any time.")}</span>
        <Switch
          checked={prefs.data.whatsapp}
          disabled={write.isPending}
          aria-label={tr("WhatsApp messages")}
          onCheckedChange={(checked) => write.mutate(checked)}
        />
      </label>
      <div className="flex flex-wrap items-end gap-2">
        <div className="space-y-1.5">
          <Label htmlFor="wa-number">{tr("WhatsApp number")}</Label>
          <Input
            id="wa-number"
            dir="ltr"
            inputMode="tel"
            placeholder="+201001234567"
            value={shown}
            aria-invalid={!numberOk}
            onChange={(e) => setNumber(e.target.value)}
          />
        </div>
        <Button
          size="sm"
          variant="outline"
          disabled={!numberOk || number === null || saveNumber.isPending}
          onClick={() => saveNumber.mutate({ whatsappNumber: shown.trim() }, { onSuccess: () => setNumber(null) })}
        >
          {tr("Save number")}
        </Button>
      </div>
      {!numberOk ? <p className="text-xs text-error">{tr("Use the international format, for example +201001234567.")}</p> : null}
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {toApiError(error).message || tr("We could not save that. Try again in a moment.")}
        </p>
      ) : null}
    </Panel>
  );
}
