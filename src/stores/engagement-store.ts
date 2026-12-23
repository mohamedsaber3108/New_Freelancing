/**
 * Client-side journey state for problem → engagement.
 * Persisted so a user can leave and resume; maps to a future "engagement draft"
 * resource on the API.
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";

import type {
  CheckoutSummary,
  ContractSummary,
  DiscoveryTurn,
  DynamicQuote,
  ExtractedBrief,
  FundingResult,
  IntakeAttachment,
  InterviewRecord,
  MatchCandidate,
  ProposalDraft,
  RoutePathId,
  SolutionBlueprint,
} from "@/types/engagement";

export const JOURNEY_STEPS = [
  "Discover",
  "Confirm",
  "Route",
  "Design",
  "Match",
  "Shortlist",
  "Proposal",
  "Contract",
  "Fund",
] as const;

type EngagementState = {
  /** Text captured on a marketing surface and carried into /discover. */
  seed: string;
  setSeed: (seed: string) => void;
  /** Key of an anonymous intake session; sent once after login or sign-up, then cleared. */
  claimKey: string | null;
  setClaimKey: (key: string | null) => void;
  turns: DiscoveryTurn[];
  attachments: IntakeAttachment[];
  brief: ExtractedBrief | null;
  briefConfirmed: boolean;
  path: RoutePathId | null;
  blueprint: SolutionBlueprint | null;
  shortlist: MatchCandidate[];
  interviews: Record<string, InterviewRecord>;
  selectedCandidateId: string | null;
  proposal: ProposalDraft | null;
  quote: DynamicQuote | null;
  negotiationAccepted: boolean;
  contract: ContractSummary | null;
  contractAccepted: boolean;
  checkout: CheckoutSummary | null;
  funding: FundingResult | null;

  addTurn: (turn: DiscoveryTurn) => void;
  addAttachment: (attachment: IntakeAttachment) => void;
  removeAttachment: (id: string) => void;
  setBrief: (brief: ExtractedBrief) => void;
  confirmBrief: (confirmed: boolean) => void;
  setPath: (path: RoutePathId) => void;
  setBlueprint: (blueprint: SolutionBlueprint) => void;
  toggleShortlist: (candidate: MatchCandidate) => void;
  isShortlisted: (id: string) => boolean;
  saveInterview: (record: InterviewRecord) => void;
  selectCandidate: (id: string) => void;
  setProposal: (proposal: ProposalDraft) => void;
  setQuote: (quote: DynamicQuote) => void;
  acceptNegotiation: (accepted: boolean) => void;
  setContract: (contract: ContractSummary) => void;
  acceptContract: (accepted: boolean) => void;
  setCheckout: (checkout: CheckoutSummary) => void;
  setFunding: (funding: FundingResult) => void;
  reset: () => void;
};

const initial = {
  seed: "",
  claimKey: null as string | null,
  turns: [] as DiscoveryTurn[],
  attachments: [] as IntakeAttachment[],
  brief: null,
  briefConfirmed: false,
  path: null,
  blueprint: null,
  shortlist: [] as MatchCandidate[],
  interviews: {} as Record<string, InterviewRecord>,
  selectedCandidateId: null,
  proposal: null,
  quote: null,
  negotiationAccepted: false,
  contract: null,
  contractAccepted: false,
  checkout: null,
  funding: null,
};

export const useEngagementStore = create<EngagementState>()(
  persist(
    (set, get) => ({
      ...initial,
      setSeed: (seed) => set({ seed }),
      setClaimKey: (claimKey) => set({ claimKey }),
      addTurn: (turn) => set((s) => ({ turns: [...s.turns, turn] })),
      addAttachment: (attachment) => set((s) => ({ attachments: [...s.attachments, attachment] })),
      removeAttachment: (id) => set((s) => ({ attachments: s.attachments.filter((a) => a.id !== id) })),
      setBrief: (brief) => set({ brief, briefConfirmed: false }),
      confirmBrief: (confirmed) => set({ briefConfirmed: confirmed }),
      setPath: (path) => set({ path, blueprint: null }),
      setBlueprint: (blueprint) => set({ blueprint }),
      toggleShortlist: (candidate) =>
        set((s) =>
          s.shortlist.some((c) => c.id === candidate.id)
            ? { shortlist: s.shortlist.filter((c) => c.id !== candidate.id) }
            : { shortlist: [...s.shortlist, candidate] },
        ),
      isShortlisted: (id) => get().shortlist.some((c) => c.id === id),
      saveInterview: (record) =>
        set((s) => ({ interviews: { ...s.interviews, [record.candidateId]: record } })),
      selectCandidate: (id) => set({ selectedCandidateId: id }),
      setProposal: (proposal) => set({ proposal }),
      setQuote: (quote) => set({ quote }),
      acceptNegotiation: (accepted) => set({ negotiationAccepted: accepted }),
      setContract: (contract) => set({ contract }),
      acceptContract: (accepted) => set({ contractAccepted: accepted }),
      setCheckout: (checkout) => set({ checkout }),
      setFunding: (funding) => set({ funding }),
      reset: () => set({ ...initial }),
    }),
    { name: "platform-engagement" },
  ),
);

/** Index of the furthest completed step, for the journey stepper. */
export function journeyStep(state: Pick<EngagementState,
  "brief" | "briefConfirmed" | "path" | "blueprint" | "shortlist" | "proposal" | "contract" | "funding">) {
  if (state.funding) return 8;
  if (state.contract) return 7;
  if (state.proposal) return 6;
  if (state.shortlist.length) return 5;
  if (state.blueprint) return 4;
  if (state.path) return 3;
  if (state.briefConfirmed) return 2;
  if (state.brief) return 1;
  return 0;
}
