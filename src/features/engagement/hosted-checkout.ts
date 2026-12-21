/** Opens the payment provider's hosted page. Card data is typed on the provider's page and never
 * reaches our servers or this code. Pure helpers plus one browser function, so a node test can
 * check the rules without a DOM.
 *
 * MPGS (Mastercard Gateway): load `checkout.min.js` from the bank's gateway host, then
 * `Checkout.configure({ session: { id } })` and `Checkout.showPaymentPage()`. The host comes
 * from the server answer (`scriptUrl`), so no host or secret is built into the bundle. */

export type HostedCheckout = {
  provider: string;
  url: string;
  sessionId?: string;
  scriptUrl?: string;
};

type MpgsCheckoutApi = {
  configure: (config: { session: { id: string } }) => void;
  showPaymentPage: () => void;
};

const SCRIPT_PATH = "/static/checkout/checkout.min.js";

/** The page runs only a script from an https address whose path is the gateway's checkout file. */
export function isTrustedCheckoutScript(raw: string | undefined): boolean {
  if (!raw) return false;
  try {
    const url = new URL(raw);
    return url.protocol === "https:" && url.pathname === SCRIPT_PATH && !url.username && !url.password;
  } catch {
    return false;
  }
}

export function isMpgsCheckout(checkout: HostedCheckout | null | undefined): boolean {
  return checkout?.provider === "mpgs";
}

/** True when the server gave us something to open: an MPGS session or a redirect address. */
export function hasHostedCheckout(checkout: HostedCheckout | null | undefined): boolean {
  if (!checkout) return false;
  return isMpgsCheckout(checkout) ? Boolean(checkout.sessionId) : Boolean(checkout.url);
}

function loadScript(src: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${src}"]`);
    if (existing && (window as unknown as { Checkout?: MpgsCheckoutApi }).Checkout) {
      resolve();
      return;
    }
    const script = existing ?? document.createElement("script");
    script.addEventListener("load", () => resolve(), { once: true });
    script.addEventListener("error", () => reject(new Error("checkout script failed")), {
      once: true,
    });
    if (!existing) {
      script.src = src;
      script.async = true;
      document.head.appendChild(script);
    }
  });
}

/** Hands the buyer to the provider's page. Rejects when the page cannot be opened, so the caller
 * can say so. Resolves once the hand-off started; the result comes back through the return page. */
export async function openHostedCheckout(checkout: HostedCheckout): Promise<void> {
  if (isMpgsCheckout(checkout)) {
    if (!checkout.sessionId || !isTrustedCheckoutScript(checkout.scriptUrl)) {
      throw new Error("checkout session is not usable");
    }
    await loadScript(checkout.scriptUrl as string);
    const api = (window as unknown as { Checkout?: MpgsCheckoutApi }).Checkout;
    if (!api) throw new Error("checkout script did not load");
    api.configure({ session: { id: checkout.sessionId } });
    api.showPaymentPage();
    return;
  }
  if (checkout.url) {
    window.location.assign(checkout.url);
    return;
  }
  throw new Error("no checkout to open");
}
