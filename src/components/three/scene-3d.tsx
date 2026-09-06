import { ClientOnly } from "@tanstack/react-router";
import { useReducedMotion } from "motion/react";
import { Suspense, lazy, useEffect, useRef, useState, type ReactNode } from "react";

import { cn } from "@/lib/utils";
import type { SceneVariant } from "./scene";

const Scene = lazy(() => import("./scene"));

function useInView<T extends HTMLElement>(rootMargin = "200px") {
  const ref = useRef<T>(null);
  const [inView, setInView] = useState(false);
  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === "undefined") {
      setInView(true);
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.isIntersecting && setInView(true)),
      { rootMargin },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [rootMargin]);
  return { ref, inView };
}

function useIsSmallScreen() {
  const [small, setSmall] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(max-width: 767px)");
    const update = () => setSmall(mq.matches);
    update();
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, []);
  return small;
}

/**
 * Lazy, viewport-gated 3D. Renders a static fallback during SSR, before the
 * canvas enters the viewport, and whenever the visual is decorative only.
 */
export function Scene3D({
  variant,
  className,
  fallback,
  label,
}: {
  variant: SceneVariant;
  className?: string;
  fallback?: ReactNode;
  /** Screen-reader description; omit for purely decorative scenes. */
  label?: string;
}) {
  const { ref, inView } = useInView<HTMLDivElement>();
  const reduced = useReducedMotion() ?? false;
  const small = useIsSmallScreen();

  const placeholder = fallback ?? (
    <div className="size-full rounded-[2rem] border border-border/70 bg-surface/60 grid-noise" />
  );

  return (
    <div
      ref={ref}
      className={cn("relative isolate", className)}
      {...(label ? { role: "img", "aria-label": label } : { "aria-hidden": true })}
    >
      <ClientOnly fallback={placeholder}>
        {inView ? (
          <Suspense fallback={placeholder}>
            <Scene variant={variant} simplified={small} still={reduced} />
          </Suspense>
        ) : (
          placeholder
        )}
      </ClientOnly>
    </div>
  );
}
