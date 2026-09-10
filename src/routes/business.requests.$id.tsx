import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { RequestDetail } from "@/features/org/request-detail";

export const Route = createFileRoute("/business/requests/$id")({
  head: () => meta("Request — USAM business workspace", "Problem, clarification, routing, quotes and matches for this request."),
  component: function RequestRoute() {
    const { id } = Route.useParams();
    return <RequestDetail persona="business" id={id} />;
  },
});
