/**
 * The official USAM wordmark.
 *
 * Rendered as a self-contained inline SVG (no external asset dependency, works on any host)
 * with lightweight, GPU-friendly CSS animation:
 *   - a gentle "spark" that pulses above the U (the brand accent),
 *   - a soft entrance draw on first paint,
 *   - a subtle lift + accent shift on hover.
 *
 * `currentColor` drives the wordmark tone so the tone logic (auto / light / dark) just sets
 * the text color — dark on light surfaces, white on dark/teal surfaces. The teal accent stays
 * constant so the brand mark is recognizable on any background.
 */
import { cn } from "@/lib/utils";

export type LogoTone = "auto" | "light" | "dark";

const ACCENT = "#14b8a6"; // teal-500, brand accent
const ACCENT_DEEP = "#0f766e"; // teal-700

export function UsamLogo({
  className,
  tone = "auto",
  title = "USAM",
  animated = true,
}: {
  className?: string;
  /** auto: dark in light mode, light in dark mode. light: always white (for teal/dark surfaces). */
  tone?: LogoTone;
  title?: string;
  /** Set false to render a static mark (e.g. for print / reduced motion contexts). */
  animated?: boolean;
}) {
  return (
    <span
      className={cn(
        "usam-logo group inline-flex items-center",
        animated && "usam-logo--animated",
        // The size classes (e.g. h-7) are passed via className and applied here so
        // the inner SVG can fill the wrapper height while keeping its aspect ratio.
        className,
      )}
      data-tone={tone}
    >
      <svg
        role="img"
        aria-label={title}
        viewBox="0 0 148 40"
        className={cn(
          "usam-logo__svg block h-full w-auto select-none overflow-visible",
          tone === "auto" && "text-foreground",
          tone === "light" && "text-white",
          tone === "dark" && "text-[#0f172a]",
        )}
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <title>{title}</title>

        {/* ---- The stylized U (a rounded "cup" that opens upward) ---- */}
        <path
          className="usam-logo__u"
          d="M8 8 v14 a13 13 0 0 0 26 0 V8"
          stroke={ACCENT_DEEP}
          strokeWidth="6.5"
          strokeLinecap="round"
        />

        {/* ---- The animated spark / sprout above the U ---- */}
        <g className="usam-logo__spark">
          <circle cx="21" cy="6" r="3.4" fill={ACCENT} />
          <path
            d="M21 2.2 l1.5 2.6 h-3 z"
            fill={ACCENT}
            opacity="0.85"
          />
        </g>

        {/* ---- Wordmark: "SAM" in the current text color, tight tracking ---- */}
        <text
          x="44"
          y="29"
          fill="currentColor"
          fontFamily="'Inter Tight', Inter, system-ui, sans-serif"
          fontSize="26"
          fontWeight="800"
          letterSpacing="-0.5"
        >
          SAM
        </text>

        {/* ---- Accent underline that draws in on entrance / hover ---- */}
        <path
          className="usam-logo__underline"
          d="M44 34 H120"
          stroke={ACCENT}
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>

      {/* Scoped animation styles — kept inline so they ship with the component
          regardless of the global CSS pipeline, and respect reduced-motion. */}
      <style>{`
        .usam-logo { line-height: 0; }
        .usam-logo__svg { transition: transform 220ms cubic-bezier(.22,1,.36,1); }
        .usam-logo:hover .usam-logo__svg { transform: translateY(-1px) scale(1.02); }

        .usam-logo__u {
          transform-box: fill-box;
          transform-origin: center;
        }

        .usam-logo__spark {
          transform-box: fill-box;
          transform-origin: 21px 6px;
        }

        .usam-logo__underline {
          stroke-dasharray: 76;
          stroke-dashoffset: 76;
        }

        .usam-logo--animated .usam-logo__underline {
          animation: usam-underline-draw 900ms 200ms cubic-bezier(.22,1,.36,1) forwards;
        }
        .usam-logo--animated:hover .usam-logo__underline {
          animation: usam-underline-draw 500ms cubic-bezier(.22,1,.36,1) forwards;
        }

        .usam-logo--animated .usam-logo__spark {
          animation: usam-spark-pulse 2.8s ease-in-out infinite;
        }

        @keyframes usam-underline-draw {
          to { stroke-dashoffset: 0; }
        }

        @keyframes usam-spark-pulse {
          0%, 100% { transform: translateY(0) scale(1); opacity: 1; }
          50% { transform: translateY(-1.5px) scale(1.18); opacity: 0.85; }
        }

        @media (prefers-reduced-motion: reduce) {
          .usam-logo__svg,
          .usam-logo--animated .usam-logo__spark,
          .usam-logo--animated .usam-logo__underline {
            animation: none !important;
            transition: none !important;
          }
          .usam-logo__underline { stroke-dashoffset: 0; }
        }
      `}</style>
    </span>
  );
}
