/**
 * Rules of the off-platform invoice form (Spec 10 task 9). Plain data and functions with no
 * imports, so a node test can run them. The server stays the judge (POST /freelancer/invoices);
 * these checks only save a round trip and mirror its limits.
 */

/** Same ceiling as the server's payment-link amount limit (MAX_LINK_AMOUNT). */
export const MAX_AMOUNT = 1_000_000;

export type InvoiceDraft = {
  clientName: string;
  clientEmail: string;
  title: string;
  description: string;
  amount: string;
  dueDate: string;
};

export type InvoiceField = keyof InvoiceDraft;

export const emptyDraft = (): InvoiceDraft => ({
  clientName: "",
  clientEmail: "",
  title: "",
  description: "",
  amount: "",
  dueDate: "",
});

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const AMOUNT = /^\d+(\.\d{1,2})?$/;

/** Names of the fields that are not valid; empty means the form can be sent. */
export function validateDraft(d: InvoiceDraft): InvoiceField[] {
  const bad: InvoiceField[] = [];
  const name = d.clientName.trim();
  if (!name || name.length > 120) bad.push("clientName");
  const title = d.title.trim();
  if (!title || title.length > 200) bad.push("title");
  const amount = d.amount.trim();
  if (!AMOUNT.test(amount) || Number(amount) <= 0 || Number(amount) > MAX_AMOUNT) bad.push("amount");
  const email = d.clientEmail.trim();
  if (email && (!EMAIL.test(email) || email.length > 254)) bad.push("clientEmail");
  if (d.description.trim().length > 500) bad.push("description");
  if (d.dueDate && (!/^\d{4}-\d{2}-\d{2}$/.test(d.dueDate) || Number.isNaN(Date.parse(d.dueDate)))) bad.push("dueDate");
  return bad;
}

/** The request body: trimmed, optional fields left out when empty. */
export function invoiceBody(d: InvoiceDraft) {
  return {
    clientName: d.clientName.trim(),
    title: d.title.trim(),
    amount: d.amount.trim(),
    ...(d.clientEmail.trim() ? { clientEmail: d.clientEmail.trim() } : {}),
    ...(d.description.trim() ? { description: d.description.trim() } : {}),
    ...(d.dueDate ? { dueDate: d.dueDate } : {}),
  };
}

/** Fields the server named in a 400 body (`{ field: [..] }` or `{ field: ".." }`), only known ones. */
export function serverFieldErrors(details: unknown): Partial<Record<InvoiceField, string>> {
  const out: Partial<Record<InvoiceField, string>> = {};
  if (!details || typeof details !== "object") return out;
  const known = Object.keys(emptyDraft());
  for (const [key, value] of Object.entries(details as Record<string, unknown>)) {
    if (!known.includes(key)) continue;
    const text = Array.isArray(value) ? value.join(" ") : typeof value === "string" ? value : "";
    if (text) out[key as InvoiceField] = text;
  }
  return out;
}

/** English text for each field error; the form passes it through tr(). */
export const FIELD_MESSAGES: Record<InvoiceField, string> = {
  clientName: "Enter the client's name.",
  clientEmail: "Enter a valid email address.",
  title: "Enter what the invoice is for.",
  description: "Keep the description under 500 characters.",
  amount: "Enter an amount above 0 with up to two decimals.",
  dueDate: "Enter a valid date.",
};
