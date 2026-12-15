import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { after, before, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Final round, frontend part C: the off-platform invoice form (spec 10 task 9), the join-interview
// control (spec 11 task 8), the WhatsApp opt-in switch (spec 15 task 7), Arabic for the compare
// tray, and the shared DataTable in the admin screens. Real components (react-dom/server) and the
// real transport with a fake fetch.
const STUBS = { "@tanstack/react-router": new URL("./lib/stub-router.mjs", import.meta.url).pathname };
const inv = await import("../src/features/freelancer/offplatform-invoice-logic.ts");
const wa = await import("../src/features/platform/whatsapp-optin-logic.ts");
const buying = await import("../src/features/buying/buying-logic.ts");
const { phrasesAr } = await import("../src/i18n/phrases.ts");
const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");

let m;
const calls = [];
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
    import { OffPlatformInvoiceForm } from "@/features/freelancer/offplatform-invoice-form";
    import { InterviewRow } from "@/features/buying/interview-row";
    import { WhatsAppOptIn } from "@/features/platform/whatsapp-optin";
    import { CompareTray } from "@/features/discovery/compare-tray";
    import { DataTable } from "@/components/ui/data-table";
    import { I18nProvider } from "@/i18n/provider";
    import { usePreferencesStore } from "@/stores/preferences-store";
    import { useDiscoveryStore } from "@/stores/discovery-store";
    import { freelancerService } from "@/services";
    import { privacyService } from "@/services/legal";
    export { freelancerService, privacyService };

    function wrap(el, locale, data = {}) {
      seed(usePreferencesStore, { locale });
      const qc = new QueryClient();
      for (const [k, v] of Object.entries(data)) qc.setQueryData(JSON.parse(k), v);
      return renderToStaticMarkup(createElement(QueryClientProvider, { client: qc },
        createElement(I18nProvider, null, el)));
    }
    export const invoiceForm = (locale) => wrap(createElement(OffPlatformInvoiceForm), locale);
    export const interviewRow = (i, locale = "en") => wrap(createElement(InterviewRow, { i }), locale);
    export const optIn = (prefs, locale = "en", number = "") =>
      wrap(createElement(WhatsAppOptIn), locale, {
        [JSON.stringify(["privacy", "marketing-preferences"])]: prefs,
        [JSON.stringify(["platform", "notification-prefs"])]: { channels: [], digest: "off", quietHours: {}, whatsappNumber: number },
      });
    export const tray = (items, locale) => {
      seed(useDiscoveryStore, { compare: items });
      return wrap(createElement(CompareTray), locale);
    };
    export const table = (props, locale = "en") => wrap(createElement(DataTable, props), locale);
  `,
    { stubs: STUBS, env: { VITE_USE_REAL_API: "true", VITE_CALLS_ENABLED: "true" } },
  );
  globalThis.window = { location: { origin: "https://site.test", pathname: "/", search: "" } };
  const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
  globalThis.fetch = async (url, init = {}) => {
    const call = { url: new URL(String(url)).pathname, method: init.method ?? "GET", body: init.body ? JSON.parse(init.body) : undefined };
    calls.push(call);
    if (call.url.endsWith("/freelancer/invoices") && call.method === "POST") {
      if (call.body.clientName === "bad") return json(400, { success: false, message: "Check the form", errors: { amount: ["Enter a valid amount."] } });
      return json(201, { success: true, data: { invoice: { number: "INV-1" }, link: { token: "tok", amount: "100.00", currency: "EGP" } } });
    }
    return json(200, { success: true, data: { email: true, push: false, sms: false, partner: true, whatsapp: true, suppressed: false, whatsappEnabled: true } });
  };
});
after(() => {
  delete globalThis.window;
  cleanup();
});

// ── 1. off-platform invoice ───────────────────────────────────────────────────────────────────
const good = { clientName: " Mona ", clientEmail: "", title: " Logo ", description: "", amount: "1500.50", dueDate: "" };

test("invoice: a good draft passes and the body leaves out empty optional fields", () => {
  assert.deepEqual(inv.validateDraft(good), []);
  assert.deepEqual(inv.invoiceBody(good), { clientName: "Mona", title: "Logo", amount: "1500.50" });
  const full = inv.invoiceBody({ ...good, clientEmail: " a@b.co ", description: " x ", dueDate: "2027-01-31" });
  assert.deepEqual(full, { clientName: "Mona", title: "Logo", amount: "1500.50", clientEmail: "a@b.co", description: "x", dueDate: "2027-01-31" });
});

test("invoice: name, title and amount are required and the amount follows the server limits", () => {
  assert.deepEqual(inv.validateDraft(inv.emptyDraft()), ["clientName", "title", "amount"]);
  for (const amount of ["0", "-5", "abc", "10.999", "1000000.01", ""]) assert.deepEqual(inv.validateDraft({ ...good, amount }), ["amount"], amount);
  assert.deepEqual(inv.validateDraft({ ...good, amount: "1000000" }), []);
  assert.deepEqual(inv.validateDraft({ ...good, clientName: "x".repeat(121) }), ["clientName"]);
  assert.deepEqual(inv.validateDraft({ ...good, clientEmail: "nope" }), ["clientEmail"]);
  assert.deepEqual(inv.validateDraft({ ...good, dueDate: "31/01/2027" }), ["dueDate"]);
  assert.deepEqual(inv.validateDraft({ ...good, description: "x".repeat(501) }), ["description"]);
});

test("invoice: server field errors map to known fields only", () => {
  assert.deepEqual(inv.serverFieldErrors({ amount: ["Bad", "Worse"], clientName: "Needed", other: ["x"] }), { amount: "Bad Worse", clientName: "Needed" });
  assert.deepEqual(inv.serverFieldErrors(null), {});
});

test("invoice: the service posts to the create endpoint with the body", async () => {
  calls.length = 0;
  const out = await m.freelancerService.createOffPlatformInvoice(inv.invoiceBody(good));
  assert.equal(calls[0].url, "/api/v1/freelancer/invoices");
  assert.equal(calls[0].method, "POST");
  assert.equal(calls[0].body.amount, "1500.50");
  assert.equal(out.link.token, "tok");
  await assert.rejects(m.freelancerService.createOffPlatformInvoice({ clientName: "bad", title: "t", amount: "1" }), (e) => e.fieldErrors?.amount?.[0] === "Enter a valid amount.");
});

test("invoice: the form renders in English and Arabic with every field labelled", () => {
  const en = m.invoiceForm("en");
  for (const t of ["Invoice a client without an account", "Client name", "What is it for?", "Amount", "Due date (optional)", "Create invoice"]) assert.ok(en.includes(t), t);
  for (const id of ["clientName", "clientEmail", "title", "amount", "dueDate", "description"]) assert.ok(en.includes(`id="offinv-${id}"`), id);
  const ar = m.invoiceForm("ar");
  for (const t of ["اسم العميل", "إنشاء الفاتورة", "تاريخ الاستحقاق (اختياري)"]) assert.ok(ar.includes(t), t);
  assert.ok(!ar.includes("Create invoice"));
});

test("invoice: every field message has Arabic text", () => {
  for (const text of Object.values(inv.FIELD_MESSAGES)) assert.ok(phrasesAr[text], text);
  assert.ok(read("src/routes/freelancer.invoices.tsx").includes("<OffPlatformInvoiceForm />"));
});

// ── 2. join interview ─────────────────────────────────────────────────────────────────────────
const iv = (over = {}) => ({
  id: "i1", status: "confirmed", myRole: "client", providerId: "p1", providerName: "Sara", clientName: "Omar",
  slots: [], chosenStart: "2027-01-05T10:00:00Z", chosenEnd: "2027-01-05T10:30:00Z", link: "", note: "", callRoomId: null, ...over,
});

test("join: a call room wins when calls are on, a pasted https link otherwise, else nothing", () => {
  assert.equal(buying.interviewJoin(iv({ callRoomId: "r1" }), true), "call");
  assert.equal(buying.interviewJoin(iv({ callRoomId: "r1", link: "https://meet.example.com/a" }), true), "call");
  assert.equal(buying.interviewJoin(iv({ callRoomId: "r1", link: "https://meet.example.com/a" }), false), "link");
  assert.equal(buying.interviewJoin(iv({ link: "https://meet.example.com/a" }), true), "link");
  assert.equal(buying.interviewJoin(iv({ callRoomId: "r1" }), false), null);
  assert.equal(buying.interviewJoin(iv(), true), null);
  assert.equal(buying.interviewJoin(iv({ link: "http://plain.example.com" }), true), null);
  assert.equal(buying.interviewJoin(iv({ status: "proposed", callRoomId: "r1", link: "https://x.example.com" }), true), null);
  assert.equal(buying.interviewJoin(iv({ status: "cancelled", callRoomId: "r1" }), true), null);
});

test("join: the row shows the call button for a room, the link for a pasted link, nothing otherwise", () => {
  const room = m.interviewRow(iv({ callRoomId: "r1" }));
  assert.ok(room.includes("Join the interview") && !room.includes('data-testid="join-interview"'), "call panel button");
  const link = m.interviewRow(iv({ link: "https://meet.example.com/a" }));
  assert.ok(link.includes('data-testid="join-interview"') && link.includes('href="https://meet.example.com/a"') && link.includes("Join the interview"));
  assert.ok(link.includes('rel="noopener noreferrer"'));
  const none = m.interviewRow(iv());
  assert.ok(!none.includes("Join the interview") && !none.includes("join-interview"));
  const waiting = m.interviewRow(iv({ status: "proposed", callRoomId: "r1" }));
  assert.ok(!waiting.includes("Join the interview"));
});

test("join: the label has Arabic text in the row and in the call panel", () => {
  assert.ok(m.interviewRow(iv({ callRoomId: "r1" }), "ar").includes("انضم إلى المقابلة"));
  assert.ok(m.interviewRow(iv({ link: "https://meet.example.com/a" }), "ar").includes("انضم إلى المقابلة"));
  assert.ok(phrasesAr["Join the interview"]);
  assert.match(read("src/services/calls.ts"), /interviewId: string/);
});

// ── 3. WhatsApp opt-in ────────────────────────────────────────────────────────────────────────
const prefs = (over = {}) => ({ email: true, push: false, sms: false, partner: true, whatsapp: false, suppressed: false, whatsappEnabled: true, ...over });

test("whatsapp: shown only when the server says WhatsApp is on", () => {
  assert.equal(wa.showWhatsApp(prefs()), true);
  assert.equal(wa.showWhatsApp(prefs({ whatsappEnabled: false })), false);
  assert.equal(wa.showWhatsApp({ email: true, push: true }), false);
  assert.equal(wa.showWhatsApp(undefined), false);
  assert.ok(m.optIn(prefs()).includes('data-testid="whatsapp-optin"'));
  assert.equal(m.optIn(prefs({ whatsappEnabled: false })), "");
  assert.equal(m.optIn(undefined), "", "hidden while loading or on error");
});

test("whatsapp: the switch shows the saved consent and the saved number", () => {
  const off = m.optIn(prefs(), "en", "+201001234567");
  assert.ok(off.includes('aria-checked="false"') && off.includes('value="+201001234567"'));
  assert.ok(m.optIn(prefs({ whatsapp: true })).includes('aria-checked="true"'));
});

test("whatsapp: writing the consent sends the other choices back unchanged", async () => {
  assert.deepEqual(wa.marketingBody(prefs({ email: true, push: false, partner: true }), true), { email: true, push: false, sms: false, partner: true, whatsapp: true });
  calls.length = 0;
  await m.privacyService.setMarketingPreferences(wa.marketingBody(prefs(), true));
  assert.equal(calls[0].url, "/api/v1/privacy/marketing-preferences");
  assert.equal(calls[0].method, "PUT");
  assert.deepEqual(calls[0].body, { email: true, push: false, sms: false, partner: true, whatsapp: true });
});

test("whatsapp: number format matches the server (E.164)", () => {
  for (const ok of ["+201001234567", "+14155552671"]) assert.equal(wa.validWhatsAppNumber(ok), true, ok);
  for (const bad of ["01001234567", "+0123456789", "+20 100 123", "+2010", "abc"]) assert.equal(wa.validWhatsAppNumber(bad), false, bad);
});

test("whatsapp: English and Arabic text, and the screen mounts it", () => {
  assert.ok(m.optIn(prefs(), "ar").includes("رسائل واتساب") && m.optIn(prefs(), "ar").includes("حفظ الرقم"));
  assert.ok(m.optIn(prefs(), "en").includes("WhatsApp messages"));
  assert.ok(read("src/features/platform/notifications.tsx").includes("<WhatsAppOptIn />"));
});

// ── 4. compare tray in Arabic ─────────────────────────────────────────────────────────────────
const talent = (id) => ({
  id, kind: "talent", title: `T${id}`, subtitle: "S", providerName: "P", initials: "P", rating: 4, reviewCount: 1,
  price: { amount: "10", currency: "USD" }, priceSuffix: "", matchScore: 1, matchReasons: [], facets: {},
  compare: { skills: "", evidence: "", experience: "", outcome: "", reviews: "", price: "", availability: "", risk: "", timeline: "" },
});

test("compare tray: the buttons and the count read in Arabic", () => {
  const html = m.tray([talent("a"), talent("b")], "ar");
  for (const t of ["تتم المقارنة بين", "مسح", "قارن", "إزالة من المقارنة"]) assert.ok(html.includes(t), t);
  assert.ok(!html.includes(">Clear<") && !html.includes(">Compare<") && !html.includes("Comparing"));
});

test("compare tray: every label in the file has Arabic text", () => {
  const src = read("src/features/discovery/compare-tray.tsx");
  const labels = [...src.matchAll(/label: "([^"]+)"/g)].map((x) => x[1]);
  assert.ok(labels.length >= 10);
  for (const label of [...labels, "Criteria", "Comparing", "Side-by-side comparison", "Remove from compare"]) assert.ok(phrasesAr[label], label);
  assert.ok(phrasesAr["Evidence, outcome and risk sit next to price so the cheapest option is never the default answer."]);
});

// ── 5. admin lists use the shared DataTable ───────────────────────────────────────────────────
test("admin: no raw table is left under src/features/admin and the old Table part is gone", () => {
  const dir = new URL("../src/features/admin/", import.meta.url).pathname;
  const raw = readdirSync(dir).filter((f) => /<table|<Table\b|components\/ui\/table/.test(readFileSync(`${dir}${f}`, "utf8")));
  assert.deepEqual(raw, []);
  const using = readdirSync(dir).filter((f) => /<DataTable/.test(readFileSync(`${dir}${f}`, "utf8")));
  for (const f of ["ai-page.tsx", "audit-page.tsx", "content-page.tsx", "control-kit.tsx", "disputes-desk.tsx", "engines-page.tsx", "flags-page.tsx", "fraud-page.tsx", "growth-page.tsx", "staff-mfa-page.tsx", "support-page.tsx", "users-pages.tsx", "vetting-page.tsx"]) {
    assert.ok(using.includes(f), f);
  }
});

const rows = Array.from({ length: 25 }, (_, i) => ({ id: `r${i}`, name: `Row ${i}` }));
const columns = [{ id: "name", header: "Name", cell: (r) => r.name }];

test("DataTable bare: all rows, the test id, no search or paging (the server already pages)", () => {
  const html = m.table({ rows, columns, rowId: (r) => r.id, caption: "Rows", bare: true, testId: "admin-x" });
  assert.ok(html.includes('data-testid="admin-x"') && html.includes("Row 24") && html.includes("Row 0"));
  assert.ok(!html.includes("Search") && !html.includes("Next") && !html.includes("Columns"));
  assert.ok(html.includes("<caption") && html.includes('scope="col"'));
});

test("DataTable bare: an empty list keeps its header row", () => {
  const html = m.table({ rows: [], columns, rowId: (r) => r.id, caption: "Rows", bare: true });
  assert.ok(html.includes("<th") && html.includes("Name") && !html.includes("Nothing"));
});

test("DataTable: the row class marks one row, and the chrome reads in Arabic", () => {
  const html = m.table({ rows: rows.slice(0, 2), columns, rowId: (r) => r.id, caption: "Rows", rowClassName: (r) => (r.id === "r1" ? "bg-muted" : undefined) }, "ar");
  assert.equal(html.split("bg-muted\"").length - 1 >= 1, true);
  for (const t of ["الأعمدة", "السابق", "التالي", "الصفحة"]) assert.ok(html.includes(t), t);
  assert.ok(!html.includes(">Previous<"));
  const en = m.table({ rows: rows.slice(0, 2), columns, rowId: (r) => r.id, caption: "Rows" });
  assert.ok(en.includes("Previous") && en.includes("Next"));
});
