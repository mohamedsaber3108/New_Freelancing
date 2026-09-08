/**
 * Dalel — the platform's AI guide.
 * The mark is a route: a guide marker sitting on a path that turns toward an
 * outcome node. Deliberately not a robot, brain, chat bubble or sparkle.
 */
import { cn } from "@/lib/utils";

export function DalelMark({
  className,
  tone = "current",
}: {
  className?: string;
  /** "current" inherits text colour; "brand" paints the marker in primary. */
  tone?: "current" | "brand";
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden
      className={cn("size-5", className)}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {/* the route */}
      <path
        d="M4 19c4.2 0 4.2-6 8.4-6 3 0 4 2 7.6 2"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeOpacity={tone === "brand" ? 0.45 : 0.5}
        strokeDasharray="0.1 3.2"
      />
      {/* origin */}
      <circle cx="4" cy="19" r="1.7" stroke="currentColor" strokeWidth="1.6" />
      {/* guide marker turning toward the outcome */}
      <path d="M12.4 13V5.2" stroke="currentColor" strokeWidth="1.6" />
      <path
        d="M12.4 5.2 19 7.6l-6.6 2.6"
        stroke="currentColor"
        strokeWidth="1.6"
        className={tone === "brand" ? "fill-current" : undefined}
      />
    </svg>
  );
}

/** Ovria wordmark lockup: an architectural block plus the name. */
export function BrandGlyph({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden className={cn("size-5", className)}>
      <rect x="2.5" y="2.5" width="19" height="19" rx="5" stroke="currentColor" strokeWidth="1.6" />
      <path
        d="M7.5 15.5V9.2c0-.4.5-.6.8-.3l7.4 6.6c.3.3.8 0 .8-.4V8.5"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
    </svg>
  );
}
