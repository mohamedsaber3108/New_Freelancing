import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

/**
 * Accessibility smoke helper (Phase 5/8).
 *
 * Runs axe-core against the current page and asserts there are no serious/critical violations.
 * This is a SMOKE check, not a full WCAG certification — it catches obvious regressions
 * (missing labels, dialog semantics, duplicate ids, serious contrast issues) only.
 */
export async function expectNoSeriousA11yViolations(page: Page, context?: string) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();

  const serious = results.violations.filter(
    (v) => v.impact === "serious" || v.impact === "critical",
  );

  if (serious.length) {
    const summary = serious
      .map(
        (v) =>
          `  [${v.impact}] ${v.id}: ${v.help} (${v.nodes.length} node(s))\n` +
          v.nodes
            .slice(0, 3)
            .map((n) => `      ${n.target.join(" ")} :: ${(n.any[0]?.message ?? "").slice(0, 140)}`)
            .join("\n"),
      )
      .join("\n");
    // eslint-disable-next-line no-console
    console.error(`axe serious/critical violations${context ? ` on ${context}` : ""}:\n${summary}`);
  }
  expect(serious, `serious/critical a11y violations${context ? ` on ${context}` : ""}`).toEqual([]);
}
