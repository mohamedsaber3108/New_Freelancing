import { useReducedMotion } from "motion/react";

import type { Variants } from "motion/react";

/** Returns variants, neutralised when the user prefers reduced motion. */
export function useMotionVariants(variants: Variants): Variants {
  const reduced = useReducedMotion();
  if (!reduced) return variants;
  return {
    hidden: { opacity: 0 },
    visible: { opacity: 1, transition: { duration: 0.001 } },
    exit: { opacity: 0, transition: { duration: 0.001 } },
  };
}
