/**
 * The official USAM mark. The uploaded artwork is used as-is — never redrawn,
 * stretched or cropped. The artwork is black, so on dark surfaces the same file
 * is rendered inverted rather than replaced with a different drawing.
 */
import logo from "@/assets/usam-wordmark.png.asset.json";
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
    <img
      src={logo.url}
      alt={title}
      width={335}
      height={180}
      className={cn(
        "w-auto select-none object-contain",
        tone === "auto" && "dark:invert",
        tone === "light" && "invert",
        className,
      )}
      draggable={false}
    />
  );
}
