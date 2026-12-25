import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

import { demoContent, readVisibleText, score } from "../scripts/arabic-coverage.mjs";
import { SWEEP } from "./helpers/authenticated-routes";
import { PUBLIC_SWEEP } from "./helpers/public-routes";

/** Spec 32: with Arabic on, at least 95% of the interface letters on every page are Arabic. */
const LIMIT = 0.95;
const TABS = 4;

const sources = (dir: string): string[] =>
  readdirSync(dir, { withFileTypes: true, recursive: true })
    .filter((entry) => entry.isFile() && /\.tsx?$/.test(entry.name))
    .map((entry) => join(entry.parentPath, entry.name));
const read = (files: string[]) => files.map((file) => readFileSync(file, "utf8")).join("\n");
const all = sources("src");
const isDemo = demoContent(
  read(all.filter((file) => /services\/mocks|filter-options/.test(file))),
  read(all.filter((file) => !/services\/mocks|filter-options|\/i18n\/|routeTree\.gen|api\.gen/.test(file))),
);

const visits = [
  { role: null, permissions: [] as string[], paths: PUBLIC_SWEEP },
  ...SWEEP.map((entry) => ({ role: entry.role as string | null, permissions: entry.permissions, paths: entry.paths })),
];

for (const { role, permissions, paths } of visits) {
  test(`Arabic pages are Arabic: ${role ?? "guest"}`, async ({ context, baseURL }, info) => {
    test.skip(info.project.name !== "desktop-chromium", "the text is the same on a phone");
    test.setTimeout(paths.length * 6_000);
    await context.addCookies([{ name: "usam_lang", value: "ar", url: baseURL! }]);
    await context.addInitScript(
      (session) => {
        localStorage.setItem(
          "platform-preferences",
          JSON.stringify({ state: { locale: "ar", theme: "light" }, version: 0 }),
        );
        if (!session.role) return;
        const user = { id: "u1", name: "سارة", nameAr: "سارة", avatarUrl: null, email: "sara@example.test" };
        localStorage.setItem(
          "platform-auth",
          JSON.stringify({
            state: {
              status: "authenticated",
              user: { ...user, role: session.role, permissions: session.permissions },
              accessToken: "t",
              refreshToken: "t",
              onboardingComplete: true,
              emailVerified: true,
            },
            version: 0,
          }),
        );
      },
      { role, permissions },
    );

    const queue = [...paths];
    const low: string[] = [];
    await Promise.all(
      Array.from({ length: TABS }, async () => {
        const page = await context.newPage();
        for (let path = queue.shift(); path; path = queue.shift()) {
          await page.goto(path);
          await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
          await page.waitForTimeout(400);
          // The demo data answers after a short delay; until then the page shows skeletons.
          await expect(page.locator("main .animate-pulse")).toHaveCount(0, { timeout: 5_000 }).catch(() => undefined);
          await page.waitForTimeout(100);
          const result = score(await page.evaluate(readVisibleText), isDemo);
          if (result.english.length && result.share < LIMIT) {
            low.push(`${path} ${Math.round(result.share * 100)}%: ${[...new Set(result.english)].slice(0, 40).join(" | ")}`);
          }
        }
        await page.close();
      }),
    );
    expect(low, low.join("\n")).toEqual([]);
  });
}

test("the server answers each visitor in their own language", async ({ playwright, baseURL }) => {
  const visitor = () => playwright.request.newContext({ baseURL: baseURL! });
  const arabic = await (await (await visitor()).get("/about?lang=ar")).text();
  expect(arabic).toContain('<html lang="ar" dir="rtl"');
  expect(arabic).toMatch(/<title>[^<]*[\u0621-\u064a]/);
  const english = await (await (await visitor()).get("/about")).text();
  expect(english).toContain('<html lang="en" dir="ltr"');
  expect(english).toContain("Your privacy choices");
});
