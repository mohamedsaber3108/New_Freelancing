import { createFileRoute } from "@tanstack/react-router";

import { ContractPanel } from "@/features/contracts/contract-panel";
import { ContractDetailView } from "@/features/platform/contracts";

export const Route = createFileRoute("/contracts/$contractId")({
  head: () => ({
    meta: [
      { title: "Contract — USAM" },
      { name: "description", content: "Scope, milestones, terms, signatures and documents for this agreement." },
      { property: "og:title", content: "Contract — USAM" },
      { property: "og:description", content: "Scope, milestones, terms, signatures and documents." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ContractDetailPage,
});

function ContractDetailPage() {
  const { contractId } = Route.useParams();
  return (
    <>
      <div className="mx-auto max-w-5xl px-4 pt-6">
        <ContractPanel contractId={contractId} />
      </div>
      <ContractDetailView contractId={contractId} />
    </>
  );
}
