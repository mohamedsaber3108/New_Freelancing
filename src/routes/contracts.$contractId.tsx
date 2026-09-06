import { createFileRoute } from "@tanstack/react-router";

import { ContractDetailView } from "@/features/platform/contracts";

export const Route = createFileRoute("/contracts/$contractId")({
  head: () => ({
    meta: [
      { title: "Contract — Ovria" },
      { name: "description", content: "Scope, milestones, terms, signatures and documents for this agreement." },
      { property: "og:title", content: "Contract — Ovria" },
      { property: "og:description", content: "Scope, milestones, terms, signatures and documents." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ContractDetailPage,
});

function ContractDetailPage() {
  const { contractId } = Route.useParams();
  return <ContractDetailView contractId={contractId} />;
}
