import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations } from "./helpers/axe";
import { waitForMotionToSettle } from "./helpers/settle";
import { SWEEP } from "./helpers/authenticated-routes";

/**
 * axe sweep on signed-in routes (spec 14 task 6). Runs against the mock transport (a dev or
 * preview build without VITE_USE_REAL_API), with the session seeded into the persisted auth store,
 * the same way admin-shell.spec.ts does. English and Arabic.
 */
for (const locale of ["en", "ar"] as const) {
  for (const { role, permissions, paths } of SWEEP) {
    for (const path of paths) {
      test(`axe: ${role} ${path} in ${locale}`, async ({ page }) => {
        await page.addInitScript(
          ({ role, permissions, locale }) => {
            localStorage.setItem(
              "platform-auth",
              JSON.stringify({
                state: {
                  status: "authenticated",
                  user: {
                    id: "u_axe",
                    name: "Axe Tester",
                    nameAr: "مختبر",
                    email: "axe@example.test",
                    avatarUrl: null,
                    role,
                    permissions,
                    locale: "en",
                    organizationId: null,
                  },
                  accessToken: "t",
                  refreshToken: "r",
                  intent: null,
                  onboardingComplete: true,
                  emailVerified: true,
                },
                version: 0,
              }),
            );
            localStorage.setItem(
              "platform-preferences",
              JSON.stringify({ state: { locale, theme: "light" }, version: 0 }),
            );
          },
          { role, permissions, locale },
        );
        await page.goto(path);
        await page.waitForLoadState("networkidle");
        await expect(page.locator("html")).toHaveAttribute("dir", locale === "ar" ? "rtl" : "ltr");
        await page.evaluate(() =>
          Promise.all(
            document
              .getAnimations()
              .filter((a) => a.effect?.getComputedTiming().iterations !== Infinity)
              .map((a) => a.finished.catch(() => null)),
          ),
        );
        // The mock transport answers after about 420 ms inside the page (not a network request), so
        // networkidle can pass before the data renders. Wait it out, then for the entrance motion.
        await page.waitForTimeout(1200);
        await waitForMotionToSettle(page);
        await expectNoSeriousA11yViolations(page, `${role} ${path} (${locale})`);
      });
    }
  }
}
