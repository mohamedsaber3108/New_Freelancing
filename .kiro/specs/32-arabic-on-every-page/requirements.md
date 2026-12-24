# Requirements: Arabic on every page

Step 1.2. Priority: P0. Goal: Arabic mode is Arabic on every page.

Context: 36 public pages were opened with `?lang=ar`. Only 4 (home, help, features, login) were at least 80% Arabic. 29 were 20% or less, and 19 of them 5% or less, including pricing, for-freelancers, for-business, talent and services. The `test:i18n` suite passes because it compares dictionary keys, not pages.

## Requirement 1: Coverage
1. In Arabic mode, at least 95% of visible interface text in `<main>` SHALL be Arabic on every public page and every freelancer and client page. Brand names, code, user content and legal names are excluded by a short allow list.
2. Server rendering SHALL return the right language: `?lang=ar` gives `<html lang="ar" dir="rtl">` with Arabic text in the first HTML, so search engines and previews see Arabic. Today the server answers `lang="en"` and the browser changes it later.
3. Page titles and descriptions SHALL be translated.
## Requirement 2: Good Arabic
1. Copy SHALL be clear Egyptian-friendly standard Arabic, written for meaning. The glossary in `src/i18n/glossary.ts` is the single source of terms.
2. Mixed text SHALL keep punctuation and numbers in the right place (`<bdi>` or isolates). Seen today: full stops at the wrong end of sentences.
3. The Arabic legal text SHALL be marked as a draft until the owner's lawyer approves it.
## Requirement 3: It stays fixed
1. CI SHALL open each page in Arabic with real rendering and fail under the limit, listing the exact English lines.
2. A new page without Arabic SHALL not merge.
