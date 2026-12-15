/**
 * Rules of the WhatsApp opt-in switch (Spec 15 task 7, Spec 07 task 8). No imports, so a node test
 * can run them. The server decides whether WhatsApp can be used (`whatsappEnabled`); the switch
 * is not shown at all until it says yes.
 */

export type MarketingPrefs = {
  email: boolean;
  push: boolean;
  sms?: boolean;
  partner?: boolean;
  whatsapp?: boolean;
  whatsappEnabled?: boolean;
};

/** Same pattern as the server (apps/platform/whatsapp.py E164). */
const E164 = /^\+[1-9][0-9]{7,14}$/;
export const validWhatsAppNumber = (value: string): boolean => E164.test(value.trim());

/** Show the switch only when the server says WhatsApp is on. While loading or on error: hidden. */
export const showWhatsApp = (prefs: MarketingPrefs | null | undefined): boolean => prefs?.whatsappEnabled === true;

/**
 * The PUT body. The server reads a missing email/push as "off", so the other choices are sent back
 * as they are and only `whatsapp` changes.
 */
export function marketingBody(current: MarketingPrefs, whatsapp: boolean) {
  return {
    email: current.email,
    push: current.push,
    sms: current.sms ?? false,
    partner: current.partner ?? false,
    whatsapp,
  };
}
