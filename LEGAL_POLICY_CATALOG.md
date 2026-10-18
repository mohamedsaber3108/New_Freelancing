# Legal Policy Catalog

The complete set of legal documents implemented for USAM (freelancing marketplace), with route,
backend policy type, and status. Active product area = **freelancing marketplace only** (roles:
individual_client, freelancer, business_owner/member, enterprise_admin). Education / Career / Kids
product areas **do not exist** in the repository → their specialized documents are
**NOT_APPLICABLE** (not invented).

Status: **COMPLETE** = document + route + backend policy type + Legal Center/footer link +
renders EN/AR; **LEGAL_REVIEW_REQUIRED** = wording/entity/jurisdiction facts pending counsel;
**NOT_APPLICABLE** = product area not present.

## Core
| Document | Route | Backend type | Status |
|---|---|---|---|
| Terms of Service | `/legal/terms` | `terms_of_service` | COMPLETE · LEGAL_REVIEW_REQUIRED (wording) |
| Privacy Policy / Notice | `/legal/privacy` | `privacy_policy` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Cookie Policy | `/legal/cookies` | `cookie_policy` | COMPLETE |
| Acceptable Use | `/legal/acceptable-use` | `acceptable_use` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| AI & Data Use | `/legal/ai-data-use` | `ai_data_use` | COMPLETE |
| Data Rights | `/legal/data-rights` | `data_rights` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Security | `/legal/security` | `security` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Subprocessors | `/legal/subprocessors` | `subprocessors` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| International Transfers | `/legal/international-transfers` | `international_transfers` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Community Guidelines | `/legal/community` | (community) | COMPLETE |

## Financial / commercial
| Document | Route | Backend type | Status |
|---|---|---|---|
| Payment Terms | `/legal/payments` | `payment_terms` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Refund & Cancellation | `/legal/payments-refunds` | `refund_cancellation` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Payment & Card Security | `/legal/payment-security` | `payment_security` | COMPLETE · REQUIRES CONFIGURATION (entity/URL) + LEGAL_REVIEW |
| Subscription Terms | — | — | NOT_APPLICABLE (no user-facing subscription product; billing exists internally only) |
| Retainer Terms | — | — | PARTIAL (retainers exist in engine; dedicated public doc not separated — covered by Payment/Refund) |
| Wallet / Payout Terms | — | — | PARTIAL (covered within Payment Security + Payment Terms; standalone doc optional) |
| Payment Protection / Held Funds | within `/legal/payments-refunds` | — | COMPLETE (section) · "escrow" wording LEGAL_REVIEW |
| Chargeback info | within `/legal/payments-refunds` | — | COMPLETE (section) |
| Fees / Pricing disclosure | checkout + Payment Terms | — | COMPLETE (point-of-action) |

## Marketplace / role-specific
| Document | Route | Backend type | Status |
|---|---|---|---|
| Provider / Freelancer Terms | `/legal/provider-terms` | `provider_terms` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Business / Company Terms | `/legal/business-terms` | `business_terms` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Candidate / Job-Seeker Privacy | `/legal/candidate-privacy` | `candidate_privacy` | COMPLETE · LEGAL_REVIEW_REQUIRED |
| Enterprise addendum | within business terms | — | PARTIAL (enterprise covered by business terms + subprocessors + transfers) |
| IP / Content Ownership | within provider/acceptable-use | — | PARTIAL (sections; no standalone IP page) |

## Specialized (only if the product area exists)
| Document | Status |
|---|---|
| Children / Minor Privacy, Parent/Guardian Consent | NOT_APPLICABLE — no kids/minor product in repo |
| Education / Course Enrollment Terms | NOT_APPLICABLE — no education product in repo |
| Career / Recruiting-specific Notice | NOT_APPLICABLE — recruiting handled by candidate-privacy within the marketplace |
| API / Developer Terms | NOT_APPLICABLE — no public API/developer program in repo |

## Totals
- **15 backend policy types** seeded + published (`seed_legal`), each with a frontend route.
- **17 public legal routes** (15 docs + community + `/legal` hub).
- 13/15 flagged `requires_legal_review` (wording pending counsel).
