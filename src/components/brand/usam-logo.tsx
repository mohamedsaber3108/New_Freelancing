/**
 * The official USAM wordmark, rendered as a self-contained inline SVG so it works on any
 * host with no external asset dependency. `currentColor` is used for the text, so the tone
 * logic (auto / light / dark) simply drives the text color — dark on light surfaces, white
 * on dark/teal surfaces.
 */
import { cn } from "@/lib/utils";

export type LogoTone = "auto" | "light" | "dark";

export function UsamLogo({
  className,
  tone = "auto",
  title = "USAM",
}: {
  className?: string;
  /** auto: dark in light mode, light in dark mode. light: always white (for teal/dark surfaces). */
  tone?: LogoTone;
  title?: string;
}) {
  return (
    <svg
      role="img"
      aria-label={title}
      viewBox="0 0 132 32"
      className={cn(
        "w-auto select-none",
        tone === "auto" && "text-foreground",
        tone === "light" && "text-white",
        tone === "dark" && "text-[#0f2e2b]",
        className,
      )}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <title>{title}</title>
      {/* Mark: a rounded teal tile with a "U" cut, brand accent */}
      <rect x="0" y="4" width="24" height="24" rx="7" className="fill-[#0f766e]" />
      <path
        d="M7 11v6a5 5 0 0 0 10 0v-6"
        stroke="#ffffff"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      {/* Wordmark: USAM in the current text color */}
      <text
        x="32"
        y="22"
        fill="currentColor"
        fontFamily="'Inter Tight', Inter, system-ui, sans-serif"
        fontSize="19"
        fontWeight="700"
        letterSpacing="0.5"
      >
        USAM
      </text>
    </svg>
  );
}
