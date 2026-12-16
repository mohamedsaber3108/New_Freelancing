import { createElement, useEffect, useRef, type HTMLAttributes, type ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * Scroll reveal for public pages in CSS (styles.css, `[data-reveal]`), so these pages do not load
 * the motion library (spec 14 task 7: script budget and LCP).
 *
 * - Server HTML is always visible: nothing waits for JavaScript to paint.
 * - After hydration, a block that is still below the fold is hidden and its children rise in with
 *   a short stagger when it scrolls into view. A block already on screen is left as it is, so the
 *   first paint never shifts or flashes.
 * - Reduced motion or no IntersectionObserver: nothing is hidden or animated.
 *
 * For an entrance on mount (results that arrive after loading) add the `reveal-in` class instead.
 */
export function useRevealOnScroll<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    if (el.getBoundingClientRect().top < window.innerHeight) return;
    el.dataset["reveal"] = "hidden";
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        el.dataset["reveal"] = "shown";
        observer.disconnect();
      },
      { rootMargin: "0px 0px -10% 0px" },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  return ref;
}

type RevealTag = "div" | "ul" | "ol" | "section" | "article";

export function Reveal({
  as = "div",
  children,
  ...rest
}: { as?: RevealTag; children: ReactNode } & HTMLAttributes<HTMLElement>) {
  const ref = useRevealOnScroll<HTMLElement>();
  return createElement(as, { ref, ...rest }, children);
}

/**
 * Thin reading-progress bar for long marketing pages. A passive scroll listener sets scaleX once
 * per frame; no animation library.
 */
export function ScrollProgress({ className }: { className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const bar = ref.current;
    if (!bar) return;
    let frame = 0;
    const update = () => {
      frame = 0;
      const max = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.transform = `scaleX(${max > 0 ? Math.min(1, window.scrollY / max) : 0})`;
    };
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
    };
  }, []);
  return (
    <div
      ref={ref}
      aria-hidden
      style={{ transform: "scaleX(0)" }}
      className={cn(
        "fixed inset-x-0 top-0 z-50 h-0.5 origin-[0%] bg-primary rtl:origin-[100%]",
        className,
      )}
    />
  );
}
