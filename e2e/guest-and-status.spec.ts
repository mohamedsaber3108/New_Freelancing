import { expect, test } from "@playwright/test";

/** Spec 31: guests are sent to sign in and back, and the first screen on a phone stays usable. */
test("a guest on a private page goes to sign in with the way back", async ({ page }) => {
  await page.goto("/client");
  await expect(page).toHaveURL(/\/login\?redirect=%2Fclient$/);
});

test("trust, support and status are readable without an account", async ({ page }) => {
  for (const path of ["/trust-center", "/support", "/status"]) {
    await page.goto(path);
    await expect(page.locator("h1")).toBeVisible();
    await expect(page).toHaveURL(new RegExp(`${path}$`));
  }
  await expect(page.getByText("99.9%")).toHaveCount(0);
});

for (const width of [360, 390, 430]) {
  test(`cookie notice takes at most a quarter of the screen at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    const notice = page.getByRole("dialog", { name: "Your privacy choices" });
    await expect(notice).toBeVisible();
    expect((await notice.boundingBox())!.height).toBeLessThanOrEqual(211);
    const accept = await page.getByRole("button", { name: "Accept optional cookies" }).boundingBox();
    const reject = await page.getByRole("button", { name: "Reject optional cookies" }).boundingBox();
    expect(Math.abs(accept!.width - reject!.width)).toBeLessThan(2);
  });
}
