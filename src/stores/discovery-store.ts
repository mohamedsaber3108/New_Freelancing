/**
 * Client-side saved items, collections and compare selection.
 * Persisted locally today; the same shape maps to a future saved-items API.
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { DiscoveryItem, SavedItem } from "@/types/discovery";

export const DEFAULT_COLLECTION = "Shortlist";
const MAX_COMPARE = 4;

type DiscoveryState = {
  saved: SavedItem[];
  collections: string[];
  compare: DiscoveryItem[];
  isSaved: (id: string) => boolean;
  toggleSave: (item: DiscoveryItem, collection?: string) => void;
  removeSaved: (id: string) => void;
  moveToCollection: (id: string, collection: string) => void;
  createCollection: (name: string) => void;
  isComparing: (id: string) => boolean;
  toggleCompare: (item: DiscoveryItem) => void;
  clearCompare: () => void;
};

export const useDiscoveryStore = create<DiscoveryState>()(
  persist(
    (set, get) => ({
      saved: [],
      collections: [DEFAULT_COLLECTION],
      compare: [],
      isSaved: (id) => get().saved.some((s) => s.id === id),
      toggleSave: (item, collection = DEFAULT_COLLECTION) =>
        set((state) => {
          if (state.saved.some((s) => s.id === item.id)) {
            return { saved: state.saved.filter((s) => s.id !== item.id) };
          }
          const entry: SavedItem = {
            id: item.id,
            kind: item.kind,
            title: item.title,
            subtitle: item.subtitle,
            providerName: item.providerName,
            collection,
            savedAt: new Date().toISOString(),
          };
          return {
            saved: [entry, ...state.saved],
            collections: state.collections.includes(collection)
              ? state.collections
              : [...state.collections, collection],
          };
        }),
      removeSaved: (id) => set((state) => ({ saved: state.saved.filter((s) => s.id !== id) })),
      moveToCollection: (id, collection) =>
        set((state) => ({
          saved: state.saved.map((s) => (s.id === id ? { ...s, collection } : s)),
          collections: state.collections.includes(collection)
            ? state.collections
            : [...state.collections, collection],
        })),
      createCollection: (name) =>
        set((state) =>
          !name.trim() || state.collections.includes(name.trim())
            ? state
            : { collections: [...state.collections, name.trim()] },
        ),
      isComparing: (id) => get().compare.some((c) => c.id === id),
      toggleCompare: (item) =>
        set((state) => {
          if (state.compare.some((c) => c.id === item.id)) {
            return { compare: state.compare.filter((c) => c.id !== item.id) };
          }
          if (state.compare.length >= MAX_COMPARE) return state;
          return { compare: [...state.compare, item] };
        }),
      clearCompare: () => set({ compare: [] }),
    }),
    { name: "platform-discovery", partialize: (s) => ({ saved: s.saved, collections: s.collections }) },
  ),
);

export const MAX_COMPARE_ITEMS = MAX_COMPARE;
