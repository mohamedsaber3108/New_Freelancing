/** Pages that need an account. Everything else is public. /admin has its own guard (AdminShell). */
const PRIVATE_ROOTS = [
  "/account",
  "/business",
  "/calendar",
  "/client",
  "/contracts",
  "/data-room",
  "/documents",
  "/enterprise",
  "/finance",
  "/freelancer",
  "/interviews",
  "/messages",
  "/notifications",
  "/profile-setup",
  "/reviews",
  "/settings",
  "/skill-tests",
  "/verification",
  "/workspace",
];

export function isPrivatePath(pathname: string): boolean {
  return PRIVATE_ROOTS.some((root) => pathname === root || pathname.startsWith(`${root}/`));
}
