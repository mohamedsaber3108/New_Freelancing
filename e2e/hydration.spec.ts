import { expect, test, type Page } from "@playwright/test";

/**
 * Hydration guard: the server HTML of every main public page must match the first client render,
 * in English and in Arabic with the saved language already in localStorage (the way a returning
 * visitor, or the other e2e specs, arrive). React reports a mismatch as a console error or an
 * uncaught error that mentions "hydration"; any such message fails the test.
 */

const ROUTES = [
  "/",
  "/explore",
  "/features",
  "/how-it-works",
  "/pricing",
  "/about",
  "/help",
  "/legal",
  "/search",
  "/login",
  "/register",
  "/dalel",
  "/discover",
];

const LOCALES = ["en", "ar"] as const;

// React 19 production builds print "Minified React error #418/#423/#425" for the same problems.
const HYDRATION = /hydrat|minified react error #(418|423|425)/i;

async function setLocale(page: Page, locale: "en" | "ar") {
  await page.addInitScript((value) => {
    window.localStorage.setItem(
      "platform-preferences",
      JSON.stringify({ state: { locale: value, theme: "system" }, version: 0 }),
    );
  }, locale);
}

for (const locale of LOCALES) {
  for (const route of ROUTES) {
    test(`No hydration error on ${route} (${locale})`, async ({ page }) => {
      const problems: string[] = [];
      page.on("console", (msg) => {
        if (HYDRATION.test(msg.text())) problems.push(`console.${msg.type()}: ${msg.text()}`);
      });
      page.on("pageerror", (err) => {
        if (HYDRATION.test(`${err.name} ${err.message}`)) problems.push(`pageerror: ${err.message}`);
      });

      await setLocale(page, locale);
      await page.goto(route);
      await page.waitForLoadState("networkidle");
      // Late client renders (lazy chunks, effects that apply the saved language) report too.
      await page.waitForTimeout(500);

      expect(problems, `hydration errors on ${route} (${locale})`).toEqual([]);
    });
  }
}
