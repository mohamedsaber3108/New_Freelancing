import type { FreelancerService } from "@/types/freelancer";

/**
 * Pill state for a service. A rejected service has status "draft", so the
 * moderation result decides first; a paused service is shown as "hidden".
 */
export function servicePillStatus(service: Pick<FreelancerService, "status" | "moderation">): string {
  if (service.moderation?.state?.key === "rejected") return "rejected";
  if (service.status === "paused") return "hidden";
  return service.status;
}
