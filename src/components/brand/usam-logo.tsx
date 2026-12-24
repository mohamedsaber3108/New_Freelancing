/**
 * The official USAM wordmark.
 *
 * Rendered as a self-contained inline SVG (no external asset dependency, works on any host).
 * The whole wordmark is drawn with a real web font inside a correctly-sized viewBox so it
 * never clips, and the mark carries lightweight, GPU-friendly, reduced-motion-safe animation:
 *   - a teal "spark" that gently pulses above the first letter (the brand accent),
 *   - an accent underline that draws in on first paint and on hover,
 *   - a subtle lift on hover.
 *
 * `currentColor` drives the wordmark tone so the tone logic (auto / light / dark) just sets
 * the text color. The teal accent stays constant so the mark reads on any background.
 */
import { cn } from "@/lib/utils";
import { useTr } from "@/i18n/provider";

export type LogoTone = "auto" | "light" | "dark";

const ACCENT = "#14b8a6"; // teal-500, brand accent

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
  /** Set false to render a fully static mark. */
  animated?: boolean;
}) {
  const tr = useTr();
  return (
    <span
      className={cn(
        "usam-logo group inline-flex items-center leading-none",
        animated && "usam-logo--animated",
        // Size classes (e.g. h-7) are passed via className and applied to the wrapper so the
        // inner SVG fills the height and keeps its aspect ratio without clipping.
        className,
      )}
      data-tone={tone}
    >
      <svg
        role="img"
        aria-label={tr(title)}
        viewBox="0 0 150 44"
        className={cn(
          "usam-logo__svg block h-full w-auto select-none overflow-visible",
          tone === "auto" && "text-foreground",
          tone === "light" && "text-white",
          tone === "dark" && "text-[#0f172a]",
        )}
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <title>{tr(title)}</title>

        {/* Teal spark above the first letter (brand accent) */}
        <g className="usam-logo__spark">
          <circle cx="9" cy="7" r="3.2" fill={ACCENT} />
          <path d="M9 3 l1.4 2.6 h-2.8 z" fill={ACCENT} opacity="0.9" />
        </g>

        {/* Full wordmark rendered as text inside a generous viewBox (no clipping) */}
        <text
          x="2"
          y="32"
          fill="currentColor"
          fontFamily="'Inter Tight', Inter, system-ui, -apple-system, sans-serif"
          fontSize="27"
          fontWeight="800"
          letterSpacing="-0.5"
        >
          USAM
        </text>

        {/* Accent underline that draws in on entrance / hover */}
        <path
          className="usam-logo__underline"
          d="M3 39 H118"
          stroke={ACCENT}
          strokeWidth="2.6"
          strokeLinecap="round"
        />
      </svg>

      {/* Scoped animation styles — shipped with the component regardless of the global CSS
          pipeline, and disabled under prefers-reduced-motion. */}
      <style>{`
        .usam-logo__svg { transition: transform 220ms cubic-bezier(.22,1,.36,1); }
        .usam-logo:hover .usam-logo__svg { transform: translateY(-1px) scale(1.015); }

        .usam-logo__spark {
          transform-box: fill-box;
          transform-origin: 9px 7px;
        }

        .usam-logo__underline {
          stroke-dasharray: 116;
          stroke-dashoffset: 116;
        }
        .usam-logo--animated .usam-logo__underline {
          animation: usam-underline-draw 900ms 200ms cubic-bezier(.22,1,.36,1) forwards;
        }
        .usam-logo--animated:hover .usam-logo__underline {
          animation: usam-underline-draw 480ms cubic-bezier(.22,1,.36,1) forwards;
        }
        .usam-logo--animated .usam-logo__spark {
          animation: usam-spark-pulse 2.8s ease-in-out infinite;
        }

        @keyframes usam-underline-draw { to { stroke-dashoffset: 0; } }
        @keyframes usam-spark-pulse {
          0%, 100% { transform: translateY(0) scale(1); opacity: 1; }
          50% { transform: translateY(-1.5px) scale(1.2); opacity: 0.85; }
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
