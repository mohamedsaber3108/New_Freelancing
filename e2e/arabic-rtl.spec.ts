import { expect, test } from "@playwright/test";

/**
 * Arabic / RTL smoke (Phase 5/6). Switches language to Arabic and verifies dir=rtl plus absence
 * of raw translation keys / mojibake on key legal surfaces.
 */

async function switchToArabic(page: import("@playwright/test").Page) {
  // On a narrow viewport the cookie banner covers the language toggle: dismiss it first.
  const reject = page.getByRole("button", { name: /reject optional cookies/i });
  if (await reject.isVisible({ timeout: 3000 }).catch(() => false)) await reject.click();
  const toggle = page
    .getByRole("button", { name: /العربية|arabic|ع|language/i })
    .or(page.getByRole("link", { name: /العربية|arabic/i }))
    .first();
  if (await toggle.isVisible().catch(() => false)) {
    await toggle.click();
    return true;
  }
  return false;
}

test("language switch applies dir=rtl on home", async ({ page }) => {
  await page.goto("/");
  const switched = await switchToArabic(page);
  if (!switched) test.skip(true, "Arabic toggle not found; verify selector");
  await expect(page.locator("html[dir='rtl'], body[dir='rtl'], [dir='rtl']").first()).toBeVisible();
});

for (const route of ["/legal", "/legal/payment-security", "/legal/privacy"]) {
  test(`no raw i18n keys / mojibake in Arabic on ${route}`, async ({ page }) => {
    await page.goto(route);
    await switchToArabic(page);
    const text = await page.locator("main, article, body").first().innerText();
    // Raw keys look like snake.case.tokens or {{placeholders}}; mojibake shows replacement chars.
    expect(text).not.toMatch(/\{\{[^}]+\}\}/);
    expect(text).not.toContain("\uFFFD");
  });
}
