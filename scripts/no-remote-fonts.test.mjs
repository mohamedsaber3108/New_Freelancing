import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { findRemoteFont, FILES } from "./no-remote-fonts.mjs";

test("detects a Google Fonts link", () => {
  assert.equal(findRemoteFont('href: "https://fonts.googleapis.com/css2?family=Inter"'), true);
});

test("detects a remote css import", () => {
  assert.equal(findRemoteFont('@import url("https://example.com/f.css");'), true);
});

test("allows self-hosted fontsource", () => {
  assert.equal(findRemoteFont('@import "@fontsource/inter-tight/latin-400.css";'), false);
});

test("repo head and css have no remote font", () => {
  for (const f of FILES) {
    let text = "";
    try {
      text = readFileSync(new URL(`../${f}`, import.meta.url), "utf8");
    } catch {
      continue;
    }
    assert.equal(findRemoteFont(text), false, f);
  }
});
