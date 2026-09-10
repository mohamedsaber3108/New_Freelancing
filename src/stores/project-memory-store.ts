/**
 * Project memory: user-authored notes kept per project, alongside the mock
 * project record. Persisted locally so a note survives a reload until a real
 * backend service replaces this store.
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";

export type ProjectNote = {
  id: string;
  body: string;
  author: string;
  at: string;
};

type ProjectMemoryState = {
  notes: Record<string, ProjectNote[]>;
  addNote: (projectId: string, body: string, author?: string) => void;
  updateNote: (projectId: string, noteId: string, body: string) => void;
  removeNote: (projectId: string, noteId: string) => void;
};

export const useProjectMemoryStore = create<ProjectMemoryState>()(
  persist(
    (set) => ({
      notes: {},
      addNote: (projectId, body, author = "You") =>
        set((state) => ({
          notes: {
            ...state.notes,
            [projectId]: [
              {
                id: `note-${Date.now()}`,
                body,
                author,
                at: new Date().toISOString(),
              },
              ...(state.notes[projectId] ?? []),
            ],
          },
        })),
      updateNote: (projectId, noteId, body) =>
        set((state) => ({
          notes: {
            ...state.notes,
            [projectId]: (state.notes[projectId] ?? []).map((note) =>
              note.id === noteId ? { ...note, body, at: new Date().toISOString() } : note,
            ),
          },
        })),
      removeNote: (projectId, noteId) =>
        set((state) => ({
          notes: {
            ...state.notes,
            [projectId]: (state.notes[projectId] ?? []).filter((note) => note.id !== noteId),
          },
        })),
    }),
    { name: "usam-project-memory" },
  ),
);
