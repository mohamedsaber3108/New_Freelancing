# Structured data and programmatic pages: rules

Builders live in `src/components/seo/json-ld.ts`. Tests: `scripts/gaps-final-frontend.test.mjs`, `scripts/spec15-gaps.test.mjs`, `backend/tests/test_growth_seo.py`.

## FAQPage

- Emit `FAQPage` only on a page that shows real questions and answers to the reader, with the same text. Today that is `/pricing` (answers sourced in `docs/faq-sources.md`).
- `faqPageJsonLd()` returns `null` when no item has both a question and an answer, so an empty page emits nothing.
- Pages that show no Q&A (for example the skill x city and category x industry pages) carry no FAQPage.
- The test "FAQPage is used only where the same questions are shown" fails when another file calls `faqPageJsonLd` or when the pricing page stops listing the same array.
- Seller FAQ on service pages (`Service.faq`) is not marked up: it is seller-written text, and the page head is built from the API meta that does not carry it. Add it only together with a visible list built from the same data.

## Reviews and ratings

- No `AggregateRating` and no `Review` markup anywhere. `Service.rating`, `review_count`, `Provider.rating` are counters, not verified reviews.
- Add rating markup only when the backend exposes verified reviews (a review row tied to a completed order) and the page shows those reviews. The test "no rating markup exists" scans `src` for the property and the type and fails on a match.

## og:image

- The API (`GET /seo/meta/<kind>/<id>`) sends `image`: the absolute URL of the provider owner's uploaded avatar, or `""`. Services have no cover field, so a service page uses its provider's avatar. `ogImageFor()` accepts only an absolute http(s) URL with no spaces or quotes.
- No avatar means the site default `/og-default.png`. No image service, no generated image.
- Talent and service pages use it. Solutions, teams and experts have no image field and keep the default.

## Programmatic pages

| Page | Route | API | Counted unit |
| --- | --- | --- | --- |
| Skill x city | `/hire/$skill/$city` | `GET /seo/landing/<skill>/<city>` | distinct visible providers |
| Service category x industry | `/services/for/$category/$industry` | `GET /seo/sector/<category>/<industry>` | distinct visible providers with a published service in the category who list the industry |

- Both use `landing_decision()` and the setting `SEO_MIN_PROVIDERS_FOR_LANDING`. Below it the page still opens for users but carries `noindex, nofollow` and stays out of the sitemap (kinds `landing` and `sectors`).
- An unknown category or industry is empty and `noindex`.
- Hidden providers (private visibility, suspended owner) and unpublished services never count.
