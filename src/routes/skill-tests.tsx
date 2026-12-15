import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { SkillTestsPage } from "@/features/trust/skill-tests";

export const Route = createFileRoute("/skill-tests")({
  head: () => meta("Skill tests — USAM", "Timed skill tests. A pass adds a Skill-tested badge to your profile."),
  component: SkillTestsPage,
});
