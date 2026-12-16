import js from "@eslint/js";
import eslintPluginPrettier from "eslint-plugin-prettier/recommended";
import globals from "globals";
import jsxA11y from "eslint-plugin-jsx-a11y";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import tseslint from "typescript-eslint";

const HEX = /#[0-9a-fA-F]{3,8}\b/;
// Physical Tailwind utilities that break RTL. Use ms-/me-/ps-/pe-/start-/end-/text-start/text-end.
const PHYSICAL = /(?<![\w-])-?(?:ml|mr|pl|pr|left|right)-(?=[\w[])|(?<![\w-])text-(?:left|right)(?![\w-])/;

/** Design-system rules (spec 14, requirements 2.1 and 3.2). Checked on string literals and template text. */
const usamDesign = {
  rules: {
    "no-raw-hex": {
      meta: { type: "problem", schema: [], messages: { hex: "Raw hex colour. Use a design token (CSS variable / tailwind colour)." } },
      create: (context) => ({
        Literal(node) {
          if (typeof node.value === "string" && HEX.test(node.value)) context.report({ node, messageId: "hex" });
        },
        TemplateElement(node) {
          if (HEX.test(node.value.raw)) context.report({ node, messageId: "hex" });
        },
      }),
    },
    "no-physical-direction": {
      meta: {
        type: "problem",
        schema: [],
        messages: { physical: "Physical left/right class breaks RTL. Use ms-/me-/ps-/pe-/start-/end-/text-start/text-end." },
      },
      create: (context) => ({
        Literal(node) {
          if (typeof node.value === "string" && PHYSICAL.test(node.value)) context.report({ node, messageId: "physical" });
        },
        TemplateElement(node) {
          if (PHYSICAL.test(node.value.raw)) context.report({ node, messageId: "physical" });
        },
      }),
    },
  },
};

export default tseslint.config(
  { ignores: ["dist", ".output", ".vinxi", "src/types/api.gen.ts"] },
  {
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
    },
    plugins: {
      "react-hooks": reactHooks,
      "react-refresh": reactRefresh,
      "jsx-a11y": jsxA11y,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      // shortcut: a11y rules are warnings until the 16 baseline findings are fixed
      // (UX baseline task); then switch them to "error" so they block merges.
      ...Object.fromEntries(
        Object.keys(jsxA11y.flatConfigs.recommended.rules).map((name) => [name, "warn"]),
      ),
      "no-restricted-imports": [
        "error",
        {
          paths: [
            {
              name: "server-only",
              message:
                "TanStack Start does not use the Next.js `server-only` package. Rename the module to `*.server.ts` or mark it with `@tanstack/react-start/server-only`.",
            },
          ],
        },
      ],
      "react-refresh/only-export-components": ["warn", { allowConstantExport: true }],
      "@typescript-eslint/no-unused-vars": "off",
    },
  },
  {
    files: ["src/**/*.{ts,tsx}"],
    ignores: [
      "src/routeTree.gen.ts",
      "src/design-system/tokens.ts",
      "src/services/mocks/**",
      "src/i18n/**",
      "src/styles/**",
    ],
    plugins: { usam: usamDesign },
    rules: { "usam/no-raw-hex": "error", "usam/no-physical-direction": "error" },
  },
  {
    // Fixed brand colours and standalone HTML that cannot read CSS variables:
    // USAM logo accent, Google "G" logo paths, recharts attribute selector, server error page HTML,
    // generated Open Graph PNG (satori/resvg draw on the server, no CSS variables there).
    files: [
      "src/components/brand/usam-logo.tsx",
      "src/features/auth/form-parts.tsx",
      "src/components/ui/chart.tsx",
      "src/lib/error-page.ts",
      "src/server/og-image.ts",
    ],
    rules: { "usam/no-raw-hex": "off" },
  },
  {
    // shadcn primitives: `side="left|right"` APIs and centred overlays (left-[50%] + translate) are
    // physical on purpose. App code (routes, features, other components) is checked.
    // shortcut: migrate these to start-/end- and RTL-aware transforms when the primitives are next touched.
    files: ["src/components/ui/**"],
    rules: { "usam/no-physical-direction": "off" },
  },
  eslintPluginPrettier,
);
