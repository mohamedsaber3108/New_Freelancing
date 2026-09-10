import { create } from "zustand";
import { persist } from "zustand/middleware";

/**
 * Frontend-only guidance state: product tour, getting-started checklist and
 * one-time contextual hints. Persisted so it survives reloads like the other
 * journey stores.
 */
type GuidanceState = {
  tourStatus: "pending" | "running" | "done" | "skipped";
  tourStep: number;
  completedTasks: string[];
  dismissedHints: string[];
  checklistOpen: boolean;
  startTour: () => void;
  nextTourStep: () => void;
  prevTourStep: () => void;
  endTour: (status: "done" | "skipped") => void;
  resetTour: () => void;
  toggleTask: (id: string) => void;
  completeTask: (id: string) => void;
  dismissHint: (id: string) => void;
  setChecklistOpen: (open: boolean) => void;
};

export const useGuidanceStore = create<GuidanceState>()(
  persist(
    (set) => ({
      tourStatus: "pending",
      tourStep: 0,
      completedTasks: [],
      dismissedHints: [],
      checklistOpen: false,
      startTour: () => set({ tourStatus: "running", tourStep: 0 }),
      nextTourStep: () => set((s) => ({ tourStep: s.tourStep + 1 })),
      prevTourStep: () => set((s) => ({ tourStep: Math.max(0, s.tourStep - 1) })),
      endTour: (status) => set({ tourStatus: status, tourStep: 0 }),
      resetTour: () => set({ tourStatus: "pending", tourStep: 0 }),
      toggleTask: (id) =>
        set((s) => ({
          completedTasks: s.completedTasks.includes(id)
            ? s.completedTasks.filter((t) => t !== id)
            : [...s.completedTasks, id],
        })),
      completeTask: (id) =>
        set((s) =>
          s.completedTasks.includes(id) ? s : { completedTasks: [...s.completedTasks, id] },
        ),
      dismissHint: (id) =>
        set((s) =>
          s.dismissedHints.includes(id) ? s : { dismissedHints: [...s.dismissedHints, id] },
        ),
      setChecklistOpen: (checklistOpen) => set({ checklistOpen }),
    }),
    { name: "usam-guidance" },
  ),
);
