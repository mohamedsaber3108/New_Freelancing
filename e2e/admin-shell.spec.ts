import { expect, test, type Page } from "@playwright/test";

/**
 * Admin console shell (FRL-ADM-02). Runs against the mock transport (a plain dev or preview build),
 * so the sessions below are seeded straight into the persisted auth store. The staff API itself is
 * covered by the backend tests; here we check what the shell draws and who it lets in.
 */

const ALL_STAFF = [
  "admin.access",
  "support.manage",
  "moderation.manage",
  "compliance.manage",
  "dispute.manage",
  "audit.read",
];

async function seed(page: Page, opts: { permissions?: string[] | null; locale?: "en" | "ar" }) {
  await page.addInitScript(
    ({ permissions, locale }) => {
      if (permissions) {
        localStorage.setItem(
          "platform-auth",
          JSON.stringify({
            state: {
              status: "authenticated",
              user: {
                id: "u_staff",
                name: "Sam Staff",
                nameAr: "سام",
                email: "staff@example.test",
                avatarUrl: null,
                role: "platform_admin",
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
      }
      localStorage.setItem(
        "platform-preferences",
        JSON.stringify({ state: { locale, theme: "light" }, version: 0 }),
      );
    },
    { permissions: opts.permissions ?? null, locale: opts.locale ?? "en" },
  );
}

const nav = (page: Page) => page.getByRole("navigation", { name: /Admin sections|أقسام الإدارة/ });

test.describe("admin shell", () => {
  test("signed-out visitor is sent to login and Back still works", async ({ page }) => {
    await seed(page, {});
    await page.goto("/about");
    await page.goto("/admin");
    // Long timeout: a cold dev server hydrates slowly on the first page.
    await expect(page).toHaveURL(/\/login\?redirect=%2Fadmin$/, { timeout: 30_000 });
    // replace: the guarded URL is not in history, so Back lands on the page before it.
    await page.goBack();
    await expect(page).toHaveURL(/\/about/);
  });

  test("signed-in non-staff account sees the 403 frame, no sidebar", async ({ page }) => {
    await seed(page, { permissions: ["project.view"] });
    await page.goto("/admin");
    await expect(page.getByTestId("admin-forbidden")).toBeVisible();
    await expect(page.getByRole("navigation", { name: /Admin sections/ })).toHaveCount(0);
  });

  test("a section shows only when the session holds its permission", async ({ page }) => {
    await seed(page, { permissions: ["admin.access", "support.manage", "audit.read"] });
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/admin");
    const links = nav(page).getByRole("link");
    // support.manage also gates Organisations and Support (src/features/admin/sections.ts).
    await expect(links).toHaveText(["Overview", "Users", "Organisations", "Audit", "Support"]);
    await expect(nav(page).getByRole("link", { name: "Briefs" })).toHaveCount(0);
    await expect(nav(page).getByRole("link", { name: "Disputes" })).toHaveCount(0);
  });

  test("a section URL without its permission shows the forbidden frame", async ({ page }) => {
    await seed(page, { permissions: ["admin.access", "support.manage"] });
    await page.goto("/admin/disputes");
    await expect(page.getByTestId("admin-section-forbidden")).toBeVisible();
  });

  test("env bar, Demo badge and the honest empty overview on mock transport", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF });
    await page.goto("/admin");
    await expect(page.getByTestId("admin-env-bar")).toBeVisible();
    await expect(page.getByTestId("admin-demo-badge")).toBeVisible();
    await expect(page.getByText("No live numbers in demo mode")).toBeVisible();
    await expect(page.getByTestId("admin-metric-open_briefs")).toHaveCount(0);
  });

  test("Ctrl+K opens the palette with admin pages and navigates", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF });
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/admin");
    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
    await page.keyboard.press("Control+k");
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    await expect(dialog.getByRole("option", { name: "Disputes" })).toBeVisible();
    await dialog.getByRole("option", { name: "Disputes" }).click();
    await expect(page).toHaveURL(/\/admin\/disputes$/);
  });

  test("Arabic renders RTL with Arabic labels and no raw keys", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF, locale: "ar" });
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/admin");
    await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
    await expect(nav(page).getByRole("link", { name: "المستخدمون" })).toBeVisible();
    const text = await page.locator("body").innerText();
    expect(text).not.toMatch(/admin\.[a-z.]+/);
    // Sidebar sits at the start edge: the right side in RTL.
    const side = await page.locator("aside").boundingBox();
    expect(side && side.x > 640).toBe(true);
  });

  test("focus moves to <main> after navigating to another admin page", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF });
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/admin");
    await nav(page).getByRole("link", { name: "Disputes" }).click();
    await expect(page).toHaveURL(/\/admin\/disputes$/);
    await expect(page.locator("main#admin-content")).toBeFocused();
  });

  test("reduced motion turns off the page-change animation", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await seed(page, { permissions: ALL_STAFF });
    await page.goto("/admin");
    const seconds = await page
      .locator("main#admin-content")
      .evaluate((el) => parseFloat(getComputedStyle(el).animationDuration));
    expect(seconds).toBeLessThanOrEqual(0.001);
  });

  test("mobile menu closes after a link is tapped and focus lands on <main>", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF });
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto("/admin");
    await page.getByRole("button", { name: "Open menu" }).click();
    await page
      .getByRole("dialog", { name: "Admin console" })
      .getByRole("link", { name: "Contracts" })
      .click();
    await expect(page).toHaveURL(/\/admin\/contracts$/);
    await expect(page.getByRole("dialog", { name: "Admin console" })).toHaveCount(0);
    await expect(page.locator("main#admin-content")).toBeFocused();
  });

  test("RTL: the mobile menu opens from the right edge", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF, locale: "ar" });
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto("/admin");
    await page
      .getByRole("button")
      .filter({ has: page.locator("svg.lucide-menu") })
      .click();
    const sheet = page.getByRole("dialog", { name: "لوحة الإدارة" });
    await expect(sheet).toBeVisible();
    await expect
      .poll(async () => {
        const b = await sheet.boundingBox();
        return b ? Math.round(b.x + b.width) : 0;
      })
      .toBe(360); // slide-in finished, flush with the right edge
  });

  test("Overview shows an error, not a number, when the count request fails", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF });
    await page.route("**/api/v1/staff/**", (route) =>
      route.fulfill({ status: 500, contentType: "application/json", body: "{}" }),
    );
    await page.goto("/admin");
    await expect(page.getByTestId("admin-env-bar")).toBeVisible({ timeout: 30_000 });
    // Only the real-API build runs the count query; the mock build shows the demo frame instead.
    test.skip(
      await page
        .getByTestId("admin-demo-badge")
        .isVisible()
        .catch(() => false),
      "mock transport: no count request",
    );
    await expect(page.getByText("Something went wrong")).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
    await expect(page.getByTestId("admin-metric-open_briefs")).toHaveCount(0);
    await expect(page.getByTestId("admin-metric-open_briefs-value")).toHaveCount(0);
  });

  const metricsBody = (escrow: [string | null, string | null, string | null]) => ({
    success: true,
    message: "OK",
    errors: null,
    data: {
      metrics: [
        ["open_briefs", 7, null, null],
        ["active_contracts", 3, null, null],
        ["open_disputes", 2, null, null],
        ["verification_queue", 4, null, null],
        ["escrow_held", ...escrow],
      ].map(([key, value, unit, reason]) => ({
        key,
        value,
        unit,
        reason: reason ?? (value === null ? "not tracked" : null),
        definition: "d",
        as_of: "2026-11-28T10:00:00Z",
      })),
    },
  });
  const METRICS_BODY = metricsBody([null, null, null]);

  for (const locale of ["en", "ar"] as const) {
    test(`Overview escrow in ${locale}: exact amount with currency, none held, mixed`, async ({
      page,
    }) => {
      await seed(page, { permissions: ALL_STAFF, locale });
      let body = metricsBody(["130.25", "USD", null]);
      await page.route("**/api/v1/staff/metrics/**", (route) =>
        route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(body),
        }),
      );
      await page.goto("/admin");
      await expect(page.getByTestId("admin-env-bar")).toBeVisible({ timeout: 30_000 });
      test.skip(
        await page
          .getByTestId("admin-demo-badge")
          .isVisible()
          .catch(() => false),
        "mock transport: no metrics request",
      );
      const escrow = page.getByTestId("admin-metric-escrow_held-value");
      // 130.25 is never rounded to 130, and the currency code is always there.
      await expect(escrow).toContainText(locale === "en" ? "130.25" : "١٣٠٫٢٥");
      await expect(escrow).toContainText("USD");
      await expect(escrow.locator("bdi")).toHaveCount(1);

      // Nothing held: the reason text, not a bare 0.
      body = metricsBody([null, null, "none held"]);
      await page.reload();
      await expect(escrow).toHaveText(locale === "en" ? "None held" : "لا مبلغ محتجز");

      // Mixed currencies: null with the "not available" text.
      body = metricsBody([null, null, "more than one currency; not summed"]);
      await page.reload();
      await expect(escrow).toHaveText(locale === "en" ? "Not available" : "غير متاح");
    });
  }

  for (const locale of ["en", "ar"] as const) {
    test(`Overview cards in ${locale}: numbers, definitions, null shown as not available`, async ({
      page,
    }) => {
      await seed(page, { permissions: ALL_STAFF, locale });
      await page.route("**/api/v1/staff/metrics/**", (route) =>
        route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify(METRICS_BODY),
        }),
      );
      await page.goto("/admin");
      await expect(page.getByTestId("admin-env-bar")).toBeVisible({ timeout: 30_000 });
      test.skip(
        await page
          .getByTestId("admin-demo-badge")
          .isVisible()
          .catch(() => false),
        "mock transport: no metrics request",
      );
      const briefs = page.getByTestId("admin-metric-open_briefs");
      await expect(briefs).toBeVisible({ timeout: 30_000 });
      await expect(briefs).toContainText(locale === "en" ? "7" : "٧");
      await expect(briefs).toContainText(
        locale === "en" ? "Client requests that are not draft" : "طلبات العملاء",
      );
      const escrow = page.getByTestId("admin-metric-escrow_held-value");
      await expect(escrow).toHaveText(locale === "en" ? "Not available" : "غير متاح");
      expect(await page.locator("body").innerText()).not.toMatch(/admin\.[a-z_.]+/);
      await expect(page.locator("html")).toHaveAttribute("dir", locale === "ar" ? "rtl" : "ltr");
    });
  }

  test("360 px: menu button opens the sections, no sideways scroll", async ({ page }) => {
    await seed(page, { permissions: ALL_STAFF });
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto("/admin");
    await expect(page.locator("aside")).toBeHidden();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(overflow).toBe(false);
    await page.getByRole("button", { name: "Open menu" }).click();
    await expect(page.getByRole("dialog").getByRole("link", { name: "Contracts" })).toBeVisible();
  });
});
