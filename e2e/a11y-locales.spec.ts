import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations } from "./helpers/axe";
import { waitForMotionToSettle } from "./helpers/settle";
import { PUBLIC_SWEEP } from "./helpers/public-routes";

/**
 * axe sweep (spec 14, task 6): every static public page in English and Arabic (see helpers/public-routes.ts).
 * The locale is set the way the app stores it (zustand persist, key "platform-preferences"),
 * so the page renders in that language from the first paint.
 */
const PAGES = PUBLIC_SWEEP;

for (const locale of ["en", "ar"] as const) {
  for (const path of PAGES) {
    test(`axe: ${path} in ${locale} has no serious or critical violations`, async ({ page }) => {
      await page.addInitScript((value) => {
        window.localStorage.setItem(
          "platform-preferences",
          JSON.stringify({ state: { locale: value, theme: "light" }, version: 0 }),
        );
      }, locale);
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      await expect(page.locator("html")).toHaveAttribute("dir", locale === "ar" ? "rtl" : "ltr");
      // Let finite entrance animations finish before axe samples colours (looping ones never finish).
      await page.evaluate(() =>
        Promise.all(
          document
            .getAnimations()
            .filter((a) => a.effect?.getComputedTiming().iterations !== Infinity)
            .map((a) => a.finished.catch(() => null)),
        ),
      );
      await page.waitForTimeout(1500); // JS-driven entrance transitions (cookie banner) are not in getAnimations
      await waitForMotionToSettle(page);
      await expectNoSeriousA11yViolations(page, `${path} (${locale})`);
    });
  }
}
