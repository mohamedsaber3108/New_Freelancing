/**
 * Signed-in routes the axe sweep visits (spec 14 task 6), per seeded role.
 * Every path must exist as a route file: scripts/a11y-routes.test.mjs checks that.
 */
export type SweepRole = {
  role: "freelancer" | "business_owner" | "individual_client" | "platform_admin";
  permissions: string[];
  paths: string[];
};

export const SWEEP: SweepRole[] = [
  {
    role: "freelancer",
    permissions: [],
    paths: [
      "/freelancer",
      "/freelancer/proposals",
      "/freelancer/earnings",
      "/freelancer/projects",
      "/freelancer/services",
      "/messages",
      "/notifications",
      "/settings/profile",
    ],
  },
  {
    role: "business_owner",
    permissions: [],
    paths: ["/business", "/business/requests", "/business/finance", "/business/members"],
  },
  {
    role: "individual_client",
    permissions: [],
    paths: ["/dalel", "/messages", "/notifications", "/settings/security"],
  },
  {
    role: "platform_admin",
    permissions: ["admin.access", "support.manage", "moderation.manage", "audit.read"],
    paths: ["/admin", "/admin/users", "/admin/finance", "/admin/audit"],
  },
];
