import { expect, test, type Page } from "@playwright/test";

/**
 * FUX-01: browser Back must return to the previous page.
 * For each main route (A) in EN and AR: open A, click an internal link to B, press Back, expect A.
 * Run locally with E2E_LOCAL=1 (config starts the Vite dev server).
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
const LINKS_PER_ROUTE = 3;

async function setLocale(page: Page, locale: "en" | "ar") {
  await page.addInitScript((value) => {
    window.localStorage.setItem(
      "platform-preferences",
      JSON.stringify({ state: { locale: value, theme: "system" }, version: 0 }),
    );
  }, locale);
}

// Wait until React has hydrated the page (the app sets html[data-hydrated] in an effect) and the
// saved language is applied. Clicking before that hits server HTML that React may still replace.
async function waitForHydration(page: Page, locale: "en" | "ar") {
  await page.waitForFunction(
    (value) =>
      document.documentElement.dataset.hydrated === "true" &&
      document.documentElement.lang === value,
    locale,
  );
}

// Load a page and wait for hydration. The cookie banner would cover links, so dismiss it.
async function openPage(page: Page, route: string, locale: "en" | "ar") {
  await page.goto(route);
  await waitForHydration(page, locale);
  // The banner is found by its Cookie Policy link, not by its name, which is translated.
  const banner = page.getByRole("dialog").filter({ has: page.locator("a[href='/legal/cookies']") });
  // A visitor who already decided has data-cookie-decided on <html> (inline script in __root.tsx);
  // after hydration the banner is gone for them and stays for a first visit.
  const decided = await page.evaluate(() =>
    document.documentElement.hasAttribute("data-cookie-decided"),
  );
  if (decided) {
    await expect(banner).toHaveCount(0);
  } else {
    await banner.getByRole("button").nth(1).click();
    await expect(banner).toHaveCount(0);
  }
}

async function internalTargets(page: Page, from: string): Promise<string[]> {
  const hrefs = await page.$$eval("a[href^='/']", (anchors) =>
    anchors
      .filter((a) => (a as HTMLElement).offsetParent !== null)
      .map((a) => a.getAttribute("href") ?? ""),
  );
  const seen = new Set<string>();
  for (const href of hrefs) {
    const path = href.split(/[?#]/)[0];
    if (!path || path === from || path.startsWith("//") || /\.(xml|png|pdf)$/.test(path)) continue;
    seen.add(href);
  }
  return [...seen].slice(0, LINKS_PER_ROUTE);
}

// A signed-in client with the product tour running (the tour's first stop is /dalel).
async function startRunningTour(page: Page, locale: "en" | "ar") {
  await setLocale(page, locale);
  await page.addInitScript(() => {
    window.localStorage.setItem(
      "platform-auth",
      JSON.stringify({
        state: {
          status: "authenticated",
          user: {
            id: "u_e2e",
            name: "E2E Client",
            nameAr: "عميل",
            email: "e2e@example.com",
            avatarUrl: null,
            role: "individual_client",
            permissions: [],
            locale: "en",
            organizationId: null,
          },
          accessToken: "e2e",
          refreshToken: "e2e",
          onboardingComplete: true,
          emailVerified: true,
        },
        version: 0,
      }),
    );
    window.localStorage.setItem(
      "usam-guidance",
      JSON.stringify({ state: { tourStatus: "running", tourStep: 0 }, version: 0 }),
    );
  });
}

for (const locale of LOCALES) {
  test(`Back works while the product tour is running (${locale})`, async ({ page }) => {
    await startRunningTour(page, locale);
    await page.goto("/dalel");
    await page.waitForLoadState("networkidle");
    const tourName = locale === "ar" ? "جولة في المنصة" : "Product tour";
    await expect(page.getByRole("dialog", { name: tourName })).toBeVisible();
    const first = page.url();
    const searchLink = page.locator("a[href='/search']:visible").first();
    // On a narrow viewport the header links sit behind the menu button.
    if (!(await searchLink.isVisible().catch(() => false))) {
      await page.getByRole("button", { name: "Open menu" }).click();
    }
    await searchLink.click();
    await expect(page).toHaveURL(/\/search(\?|$)/);
    // The tour must not drag the user back to its stop after a normal navigation.
    await page.waitForTimeout(1500);
    await expect(page).toHaveURL(/\/search(\?|$)/);
    await page.goBack();
    await expect(page).toHaveURL(first);
  });
}

for (const locale of LOCALES) {
  for (const route of ROUTES) {
    test(`Back returns to ${route} (${locale})`, async ({ page }) => {
      test.setTimeout(90_000);
      await setLocale(page, locale);
      await openPage(page, route, locale);
      const startPath = new URL(page.url()).pathname;
      const targets = await internalTargets(page, startPath);
      test.skip(targets.length === 0, `no internal links on ${route}`);

      for (const href of targets) {
        await openPage(page, route, locale);
        const before = page.url();
        await page.locator(`a[href='${href}']:visible`).first().click();
        await page.waitForURL((url) => url.href !== before);
        await waitForHydration(page, locale);
        await page.goBack();
        await expect(page, `Back from ${href} should return to ${route}`).toHaveURL(before);
      }
    });
  }
}
