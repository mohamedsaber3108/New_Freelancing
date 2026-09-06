import type { Transition, Variants } from "motion/react";

import { durations, easings } from "@/design-system/tokens";

const std: Transition = { duration: durations.base, ease: easings.standard };
const fast: Transition = { duration: durations.fast, ease: easings.standard };

export const fadeIn: Variants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: std },
  exit: { opacity: 0, transition: fast },
};

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 16 },
  visible: { opacity: 1, y: 0, transition: std },
  exit: { opacity: 0, y: -8, transition: fast },
};

export const fadeDown: Variants = {
  hidden: { opacity: 0, y: -16 },
  visible: { opacity: 1, y: 0, transition: std },
  exit: { opacity: 0, y: 8, transition: fast },
};

export const slideIn: Variants = {
  hidden: { opacity: 0, x: 24 },
  visible: { opacity: 1, x: 0, transition: std },
  exit: { opacity: 0, x: 24, transition: fast },
};

export const scaleIn: Variants = {
  hidden: { opacity: 0, scale: 0.96 },
  visible: { opacity: 1, scale: 1, transition: std },
  exit: { opacity: 0, scale: 0.98, transition: fast },
};

export const stagger = (delay = 0.06): Variants => ({
  hidden: {},
  visible: { transition: { staggerChildren: delay, delayChildren: 0.04 } },
});

export const modal: Variants = {
  hidden: { opacity: 0, scale: 0.97, y: 8 },
  visible: { opacity: 1, scale: 1, y: 0, transition: { ...std, ease: easings.emphasis } },
  exit: { opacity: 0, scale: 0.98, y: 4, transition: fast },
};

export const drawer: Variants = {
  hidden: { x: "100%" },
  visible: { x: 0, transition: { ...std, ease: easings.emphasis } },
  exit: { x: "100%", transition: fast },
};

export const popover: Variants = scaleIn;

export const pageTransition: Variants = {
  hidden: { opacity: 0, y: 12 },
  visible: { opacity: 1, y: 0, transition: { duration: durations.base, ease: easings.emphasis } },
  exit: { opacity: 0, y: -8, transition: fast },
};

export const successPulse: Variants = {
  hidden: { scale: 0.8, opacity: 0 },
  visible: { scale: 1, opacity: 1, transition: { type: "spring", stiffness: 320, damping: 20 } },
};

export const errorShake: Variants = {
  hidden: { x: 0 },
  visible: { x: [0, -6, 6, -3, 0], transition: { duration: durations.slow } },
};

export const loadingPulse: Variants = {
  visible: { opacity: [0.5, 1, 0.5], transition: { duration: 1.4, repeat: Infinity } },
};

export const motionPresets = {
  fadeIn,
  fadeUp,
  fadeDown,
  slideIn,
  scaleIn,
  modal,
  drawer,
  popover,
  pageTransition,
  success: successPulse,
  error: errorShake,
  loading: loadingPulse,
};

export type MotionPreset = keyof typeof motionPresets;
