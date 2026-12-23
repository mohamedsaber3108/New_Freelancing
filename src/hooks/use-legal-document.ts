/**
 * Legal document hook (Phase 2) — backend is the source of truth for displayed policy content.
 *
 * Fetches the current published PolicyVersion for a frontend docKey from the real API. The static
 * `legalDocuments` content is retained ONLY as a safe fallback for when the API is unreachable or
 * a document is not yet seeded in the backend, so the public pages never regress to an empty state.
 */
import { useQuery } from "@tanstack/react-query";

import { legalDocuments } from "@/features/marketing/legal-documents";
import { legalService, type ServerPolicyVersion } from "@/services/legal";

/** Frontend docKey → backend policy_type (underscored enum). */
const DOC_KEY_TO_POLICY_TYPE: Record<string, string> = {
  terms: "terms_of_service",
  privacy: "privacy_policy",
  cookies: "cookie_policy",
  "acceptable-use": "acceptable_use",
  "ai-data-use": "ai_data_use",
  payments: "payment_terms",
  "payments-refunds": "refund_cancellation",
  "payment-security": "payment_security",
  "data-rights": "data_rights",
  security: "security",
  "provider-terms": "provider_terms",
  "business-terms": "business_terms",
  "candidate-privacy": "candidate_privacy",
  subprocessors: "subprocessors",
  "international-transfers": "international_transfers",
  // "community" is frontend-only (no backend policy type) → always uses static fallback.
};

export type LegalSection = { heading: string; body: string; headingAr?: string; bodyAr?: string };

export type ResolvedLegalDocument = {
  title: string;
  titleAr: string | undefined;
  intro: string;
  introAr: string | undefined;
  sections: LegalSection[];
  updated: string;
  version: string | undefined;
  effective: string | undefined;
  requiresLegalReview: boolean;
  /** "backend" when served from the published PolicyVersion, "static" when using the fallback. */
  source: "backend" | "static";
};

function fromStatic(docKey: keyof typeof legalDocuments): ResolvedLegalDocument {
  const doc = legalDocuments[docKey] as ResolvedLegalDocument &
    Record<string, unknown> & { sections: LegalSection[] };
  return {
    title: doc.title,
    titleAr: (doc as { titleAr?: string }).titleAr,
    intro: (doc as { intro: string }).intro,
    introAr: (doc as { introAr?: string }).introAr,
    sections: doc.sections ?? [],
    updated: (doc as { updated: string }).updated,
    version: (doc as { version?: string }).version,
    effective: (doc as { effective?: string }).effective,
    requiresLegalReview: (doc as { requiresLegalReview?: boolean }).requiresLegalReview === true,
    source: "static",
  };
}

function fromServer(
  v: ServerPolicyVersion & {
    titleAr?: string;
    bodyAr?: string;
    sections?: LegalSection[];
    updatedLabel?: string;
  },
  fallback: ResolvedLegalDocument,
): ResolvedLegalDocument {
  const sections = Array.isArray(v.sections) && v.sections.length ? v.sections : fallback.sections;
  return {
    title: v.title || fallback.title,
    titleAr: v.titleAr || fallback.titleAr,
    intro: v.body || fallback.intro,
    introAr: v.bodyAr || fallback.introAr,
    sections,
    updated: v.updatedLabel || fallback.updated,
    version: v.semanticVersion || fallback.version,
    effective: (v.effectiveAt ?? "").slice(0, 10) || fallback.effective,
    requiresLegalReview: fallback.requiresLegalReview,
    source: "backend",
  };
}

export function useLegalDocument(docKey: keyof typeof legalDocuments): {
  doc: ResolvedLegalDocument;
  isLoading: boolean;
  isError: boolean;
} {
  const fallback = fromStatic(docKey);
  const policyType = DOC_KEY_TO_POLICY_TYPE[docKey as string];

  const query = useQuery({
    queryKey: ["legal", "document", policyType],
    queryFn: () => legalService.currentVersion(policyType as string),
    enabled: Boolean(policyType),
    retry: 1,
    staleTime: 5 * 60 * 1000,
  });

  // Backend content wins when available; otherwise the static fallback keeps pages non-empty.
  const doc =
    query.data && !query.isError ? fromServer(query.data as never, fallback) : fallback;

  return { doc, isLoading: Boolean(policyType) && query.isLoading, isError: query.isError };
}
