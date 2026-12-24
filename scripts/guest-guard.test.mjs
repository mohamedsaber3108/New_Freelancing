// Spec 31 req 2: a guest never sees a private page or a raw server message.
import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

let m;
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { usePreferencesStore } from "@/stores/preferences-store";
    export { isPrivatePath } from "@/lib/private-paths";
    export { sanitizeRedirect } from "@/lib/safe-redirect";
    import { errorMessage } from "@/services/error-messages";
    export function say(locale, ...args) {
      seed(usePreferencesStore, { locale });
      return errorMessage(...args);
    }
  `,
  );
});
after(() => cleanup());

test("private pages need an account and public pages do not", () => {
  for (const path of ["/client", "/client/projects/1", "/freelancer", "/business", "/enterprise", "/reviews", "/skill-tests"])
    assert.equal(m.isPrivatePath(path), true, path);
  for (const path of ["/", "/trust-center", "/support", "/status", "/for-freelancers", "/clients", "/pay/tok"])
    assert.equal(m.isPrivatePath(path), false, path);
});

test("the return address stays inside the site", () => {
  assert.equal(m.sanitizeRedirect("/finance?tab=x"), "/finance?tab=x");
  for (const bad of ["https://evil.test", "//evil.test", "/\\evil.test"]) assert.equal(m.sanitizeRedirect(bad), null);
});

test("server text is replaced by a sentence in the user's language", () => {
  const raw = "Authentication credentials were not provided.";
  assert.equal(m.say("en", "unauthorized", raw, "/platform/trust"), "Sign in to continue.");
  assert.match(m.say("ar", "unauthorized", raw, "/platform/trust"), /سجّل الدخول/);
  assert.doesNotMatch(m.say("en", "server", "KeyError: secret"), /KeyError/);
  assert.match(m.say("ar", "validation", "Add a word."), /بعض البيانات/);
  assert.equal(m.say("en", "validation", "Validation failed"), "Some details need a fix. Check them and try again.");
});

test("a sentence that says what to fix is kept", () => {
  assert.equal(m.say("en", "conflict", "You already sent an offer."), "You already sent an offer.");
  assert.equal(m.say("en", "unauthorized", "Email or password is incorrect.", "/auth/login"), "Email or password is incorrect.");
});
