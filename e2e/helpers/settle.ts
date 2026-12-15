import type { Page } from "@playwright/test";

/**
 * Wait until JS-driven entrance animations (motion sets inline opacity, which is not in
 * document.getAnimations()) have reached their end, so axe does not sample a half-faded colour.
 * Gives up after 6 seconds and lets axe run: an element that stays below full opacity is then
 * reported like any other.
 */
export async function waitForMotionToSettle(page: Page) {
  await page
    .waitForFunction(
      () =>
        [...document.querySelectorAll<HTMLElement>("[style*='opacity']")].every((el) => {
          const o = Number(getComputedStyle(el).opacity);
          return o === 0 || o === 1 || el.matches(":disabled,[aria-disabled='true']");
        }),
      undefined,
      { timeout: 6000 },
    )
    .catch(() => undefined);
  await page.waitForTimeout(300);
}
