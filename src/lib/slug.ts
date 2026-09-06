/** Deterministic slugs shared by cards, routes and mock services. */
import type { DiscoveryItem } from "@/types/discovery";

export function slugify(value: string) {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

/** Stable, unique slug: name + the numeric suffix already present in the id. */
export function slugForItem(item: Pick<DiscoveryItem, "id" | "title">) {
  const suffix = item.id.split("_")[1] ?? "1";
  return `${slugify(item.title)}-${suffix}`;
}

export const offeringRoute = {
  talent: "/talent/$username",
  service: "/services/$slug",
  solution: "/solutions/$slug",
  team: "/teams/$teamId",
  expert: "/experts/$expertId",
} as const;

export function offeringParams(kind: DiscoveryItem["kind"], slug: string) {
  switch (kind) {
    case "talent":
      return { username: slug };
    case "team":
      return { teamId: slug };
    case "expert":
      return { expertId: slug };
    default:
      return { slug };
  }
}
