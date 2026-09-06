import { motion } from "motion/react";
import { Boxes, Sparkles, Store, Target, Users } from "lucide-react";

import { useReducedMotionSafe } from "@/animations/use-reduced-motion";
import { cn } from "@/lib/utils";

const nodes = [
  { id: "talent", label: "Talent", icon: Users, x: 14, y: 20, delay: 0 },
  { id: "services", label: "Services", icon: Store, x: 82, y: 16, delay: 0.1 },
  { id: "solutions", label: "Solutions", icon: Target, x: 88, y: 66, delay: 0.2 },
  { id: "teams", label: "Teams", icon: Boxes, x: 18, y: 74, delay: 0.3 },
  { id: "outcomes", label: "Outcomes", icon: Sparkles, x: 50, y: 92, delay: 0.4 },
];

/** Decorative AI work graph: AI core connected to every delivery shape. */
export function WorkGraph({ className }: { className?: string }) {
  const reduced = useReducedMotionSafe();

  return (
    <div
      aria-hidden
      className={cn("relative aspect-square w-full max-w-xl select-none", className)}
      style={{ perspective: "1200px" }}
    >
      <motion.div
        initial={{ opacity: 0, rotateX: 22, rotateY: -14, scale: 0.94 }}
        animate={{ opacity: 1, rotateX: 14, rotateY: -8, scale: 1 }}
        transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
        className="absolute inset-0"
        style={{ transformStyle: "preserve-3d" }}
      >
        <div className="absolute inset-6 rounded-[2rem] border border-border/70 bg-card/60 grid-noise backdrop-blur-sm" />

        <svg viewBox="0 0 100 100" className="absolute inset-0 size-full" preserveAspectRatio="none">
          <defs>
            <linearGradient id="wg-line" x1="0" x2="1" y1="0" y2="1">
              <stop offset="0%" stopColor="var(--primary)" stopOpacity="0.75" />
              <stop offset="100%" stopColor="var(--cyan, var(--primary))" stopOpacity="0.25" />
            </linearGradient>
          </defs>
          {nodes.map((node) => (
            <motion.line
              key={node.id}
              x1="50"
              y1="50"
              x2={node.x}
              y2={node.y}
              stroke="url(#wg-line)"
              strokeWidth="0.4"
              initial={{ pathLength: reduced ? 1 : 0, opacity: 0 }}
              animate={{ pathLength: 1, opacity: 1 }}
              transition={{ duration: 0.8, delay: 0.3 + node.delay }}
            />
          ))}
        </svg>

        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ duration: 0.6, delay: 0.15 }}
          className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2"
          style={{ transform: "translate(-50%, -50%) translateZ(60px)" }}
        >
          <div className="relative grid size-28 place-items-center rounded-full bg-gradient-brand text-primary-foreground shadow-xl">
            {!reduced ? (
              <motion.span
                className="absolute inset-0 rounded-full bg-gradient-brand opacity-40 blur-xl"
                animate={{ scale: [1, 1.18, 1], opacity: [0.35, 0.55, 0.35] }}
                transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
              />
            ) : null}
            <span className="relative text-center text-xs font-semibold uppercase tracking-[0.16em]">
              AI
              <br />
              core
            </span>
          </div>
        </motion.div>

        {nodes.map((node) => (
          <motion.div
            key={node.id}
            initial={{ opacity: 0, scale: 0.85 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.5 + node.delay }}
            className="absolute -translate-x-1/2 -translate-y-1/2"
            style={{ left: `${node.x}%`, top: `${node.y}%`, transform: "translate(-50%, -50%) translateZ(30px)" }}
          >
            <motion.div
              animate={reduced ? undefined : { y: [0, -6, 0] }}
              transition={{ duration: 5 + node.delay * 3, repeat: Infinity, ease: "easeInOut" }}
              className="flex items-center gap-2 rounded-full border border-border/70 bg-card px-3 py-2 shadow-sm"
            >
              <node.icon className="size-4 text-primary" />
              <span className="text-xs font-medium">{node.label}</span>
            </motion.div>
          </motion.div>
        ))}
      </motion.div>
    </div>
  );
}
