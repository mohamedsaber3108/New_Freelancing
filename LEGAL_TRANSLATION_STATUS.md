# Legal Translation Status (EN / AR)

Per spec 11 §24 / 11C §17. The platform renders every legal surface in English and Arabic with
correct RTL via the i18n provider (`dir` attribute + `tr()` source-string dictionary in
`src/i18n/phrases.ts`). **Important:** Arabic legal wording is product-copy / machine-assisted and
is **LEGAL_REVIEW_REQUIRED** — it is not certified legal translation.

## Mechanism
- `LegalPage` translates headings/bodies/chrome via `tr()`; prefers an explicit `titleAr`/`introAr`
  when the document provides one (currently: `payment-security`, which carries the user-provided
  Arabic intro paragraph verbatim).
- Cookie banner, cookie preferences, signup legal copy, point-of-action notices, and the
  reacceptance interstitial all use `tr()` with EN→AR entries in `phrases.ts`.
- RTL: the i18n provider sets `dir="rtl"` for Arabic; `rtl:` Tailwind utilities handle icon/arrow
  flips.

## Status by surface
| Surface | EN | AR present | AR legal-certified |
|---|---|---|---|
| Cookie banner + preferences | ✅ | ✅ | n/a (UI copy) |
| Signup legal hierarchy | ✅ | ✅ | n/a (UI copy) |
| Reacceptance interstitial | ✅ | ✅ | n/a (UI copy) |
| Legal page chrome (version/effective/updated/nav) | ✅ | ✅ | n/a |
| Payment & Card Security — intro | ✅ | ✅ (verbatim user text) | ⚠ REQUIRES LEGAL REVIEW |
| All other legal document bodies | ✅ | ✅ via `tr()` where phrases exist; English fallback otherwise | ⚠ REQUIRES LEGAL REVIEW |

## Honest limitation
- Legal **document section bodies** are authored in English. Where an Arabic phrase exists in the
  dictionary it renders in Arabic; otherwise the English text is shown (safe fallback, never a
  broken string). Full certified Arabic legal wording for every clause is a counsel/translation
  task, flagged **LEGAL_REVIEW_REQUIRED** — not claimed complete.
- The `payment-security` Arabic intro is the exact text supplied by the product owner and still
  contains bracketed configuration placeholders (`[اسم موقعك / اسم شركتك]`, `[رابط موقعك]`) that
  must be filled from the real entity before publication.
