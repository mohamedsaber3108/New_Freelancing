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
    await expect(links).toHaveText(["Overview", "Users", "Audit"]);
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
    await expect(page.getByTestId("admin-count")).toHaveCount(0);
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
