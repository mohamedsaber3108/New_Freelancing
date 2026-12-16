import type { Role } from "@/types";

/** Role-scoped landing surface, used by protected routes after sign-in. */
export const roleHome = {
  guest: "/",
  individual_client: "/client",
  freelancer: "/freelancer",
  business_owner: "/business",
  business_member: "/business",
  enterprise_admin: "/enterprise",
  platform_admin: "/workspace",
} as const satisfies Record<Role, string>;
