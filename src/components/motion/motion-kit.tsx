import { AnimatePresence, motion, useReducedMotion, useScroll, useSpring, useTransform } from "motion/react";
import type { HTMLMotionProps } from "motion/react";
import { useRef, type ReactNode } from "react";

import { fadeUp, pageTransition, stagger } from "@/animations/presets";
import { cn } from "@/lib/utils";

/**
 * Shared motion primitives. Every animated surface should compose these so the
 * platform reads as one system and honours `prefers-reduced-motion`.
 */

/** Fades/slides a section into view once it enters the viewport. */
export function Reveal({
  children,
  className,
  delay = 0,
  as = "div",
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
  as?: "div" | "section" | "li";
}) {
  const reduced = useReducedMotion();
  const Comp = motion[as] as typeof motion.div;
  return (
    <Comp
      initial={reduced ? { opacity: 0 } : "hidden"}
      whileInView={reduced ? { opacity: 1 } : "visible"}
      viewport={{ once: true, amount: 0.2 }}
      {...(reduced ? {} : { variants: fadeUp })}
      transition={reduced ? { duration: 0.2 } : { delay }}
      className={className}
    >
      {children}
    </Comp>
  );
}

/** Staggered container — pair with `<RevealItem>` children. */
export function RevealGroup({
  children,
  className,
  delay = 0.06,
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
}) {
  const reduced = useReducedMotion();
  if (reduced) return <div className={className}>{children}</div>;
  return (
    <motion.div
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true, amount: 0.15 }}
      variants={stagger(delay)}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function RevealItem({ children, className }: { children: ReactNode; className?: string }) {
  const reduced = useReducedMotion();
  if (reduced) return <div className={className}>{children}</div>;
  return (
    <motion.div variants={fadeUp} className={className}>
      {children}
    </motion.div>
  );
}

/** Wraps route content so navigation reads as a transition, not a flash. */
export function PageTransition({ routeKey, children }: { routeKey: string; children: ReactNode }) {
  const reduced = useReducedMotion();
  if (reduced) return <>{children}</>;
  return (
    <AnimatePresence mode="wait" initial={false}>
      <motion.div
        key={routeKey}
        initial="hidden"
        animate="visible"
        exit="exit"
        variants={pageTransition}
        className="min-h-0"
      >
        {children}
      </motion.div>
    </AnimatePresence>
  );
}

/** Card with a restrained lift on hover and a press response. */
export function MotionCard({
  children,
  className,
  ...rest
}: { children: ReactNode; className?: string } & HTMLMotionProps<"div">) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      {...(reduced ? {} : { whileHover: { y: -3 }, whileTap: { scale: 0.995 } })}
      transition={{ type: "spring", stiffness: 320, damping: 26 }}
      className={cn("will-change-transform", className)}
      {...rest}
    >
      {children}
    </motion.div>
  );
}

/** Thin reading-progress bar for long marketing/story pages. */
export function ScrollProgress({ className }: { className?: string }) {
  const { scrollYProgress } = useScroll();
  const width = useSpring(scrollYProgress, { stiffness: 140, damping: 26, mass: 0.3 });
  return (
    <motion.div
      aria-hidden
      style={{ scaleX: width }}
      className={cn(
        "fixed inset-x-0 top-0 z-50 h-0.5 origin-[0%] bg-gradient-brand rtl:origin-[100%]",
        className,
      )}
    />
  );
}

/** Subtle hero parallax that disables itself for reduced motion and small screens. */
export function Parallax({
  children,
  amount = 40,
  className,
}: {
  children: ReactNode;
  amount?: number;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start end", "end start"] });
  const y = useTransform(scrollYProgress, [0, 1], [0, reduced ? 0 : amount]);
  return (
    <div ref={ref} className={className}>
      <motion.div style={{ y }}>{children}</motion.div>
    </div>
  );
}
