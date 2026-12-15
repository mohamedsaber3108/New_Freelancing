import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { z } from "zod";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const auth = await import("../src/features/auth/schemas.ts");

const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));

test("zod is on the 4.x line and the zod 3 only adapter is gone", () => {
  assert.match(pkg.dependencies.zod, /^\^4\./);
  assert.equal(pkg.dependencies["@tanstack/zod-adapter"], undefined);
  assert.equal(z.string().safeParse("a").success, true);
});

const good = {
  firstName: "Mona", lastName: "Aly", email: " mona@example.org ", password: "Abcdefghi1",
  country: "Egypt", language: "en", acceptTerms: true, acceptMarketing: false,
};

test("register: a good form passes, the email is trimmed, unknown keys are refused", () => {
  const ok = auth.registerSchema.safeParse(good);
  assert.equal(ok.success, true);
  assert.equal(ok.data.email, "mona@example.org");
  assert.equal(auth.registerSchema.safeParse({ ...good, extra: 1 }).success, false);
});

test("register: terms must be true, with our message", () => {
  const r = auth.registerSchema.safeParse({ ...good, acceptTerms: false });
  assert.equal(r.success, false);
  assert.equal(r.error.issues[0].message, "You must accept the terms to continue");
});

test("email and password messages are the ones the forms show", () => {
  const e = auth.forgotPasswordSchema.safeParse({ email: "" });
  assert.equal(e.error.issues[0].message, "Email is required");
  const bad = auth.forgotPasswordSchema.safeParse({ email: "nope" });
  assert.equal(bad.error.issues[0].message, "Enter a valid email");
  const pw = auth.registerSchema.safeParse({ ...good, password: "short" });
  assert.ok(pw.error.issues.some((i) => i.message === "Use at least 10 characters"));
});

test("reset password: the mismatch error lands on confirmPassword", () => {
  const r = auth.resetPasswordSchema.safeParse({ password: "Abcdefghi1", confirmPassword: "x" });
  assert.equal(r.success, false);
  assert.deepEqual(r.error.issues[0].path, ["confirmPassword"]);
  assert.equal(r.error.issues[0].message, "Passwords do not match");
});

test("the search route schema falls back to defaults on bad input (no adapter needed)", async () => {
  const source = readFileSync(new URL("../src/routes/search.tsx", import.meta.url), "utf8");
  assert.match(source, /validateSearch: validateSearchParams/);
  assert.ok(!/from "zod"/.test(source), "zod stays out of the route file (main bundle)");
  const { validateSearchParams } = await import("../src/features/discovery/search-params.ts");
  const schema = z.object({
    q: z.string().default("").catch(""),
    mode: z.string().default("talent").catch("talent"),
  });
  assert.deepEqual(schema.parse({}), { q: "", mode: "talent" });
  assert.deepEqual(schema.parse({ q: 5, mode: null }), { q: "", mode: "talent" });
  assert.deepEqual(schema.parse({ q: "logo", mode: "teams" }), { q: "logo", mode: "teams" });
  // The hand-written validator that replaced the schema gives the same answer for every case.
  for (const input of [{}, { q: 5, mode: null }, { q: "logo", mode: "teams" }, { q: ["a"], mode: "x" }]) {
    assert.deepEqual(validateSearchParams(input), schema.parse(input));
  }
});
