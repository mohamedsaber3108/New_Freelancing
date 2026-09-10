/**
 * Project execution state: the parts of a project that move while people work —
 * deliverable acceptance, milestone acceptance, generated invoices, recorded
 * payments and posted status updates. Persisted locally until a real backend
 * service replaces this store; UI never talks to a network directly.
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";

export type DeliverableDecision = "accepted" | "revision_requested";

export type GeneratedInvoice = {
  id: string;
  milestoneId: string;
  milestoneName: string;
  amount: string;
  issuedAt: string;
  due: string;
  status: "issued" | "paid";
};

export type RecordedPayment = {
  id: string;
  invoiceId: string;
  amount: string;
  method: string;
  at: string;
};

export type StatusUpdate = {
  id: string;
  author: string;
  body: string;
  state: "on_track" | "at_risk" | "blocked" | "completed";
  at: string;
};

export type ProjectExecution = {
  deliverables: Record<string, { decision: DeliverableDecision; note: string; at: string }>;
  milestones: Record<string, { accepted: boolean; at: string }>;
  invoices: GeneratedInvoice[];
  payments: RecordedPayment[];
  updates: StatusUpdate[];
};

export const EMPTY_EXECUTION: ProjectExecution = {
  deliverables: {},
  milestones: {},
  invoices: [],
  payments: [],
  updates: [],
};

type State = {
  byProject: Record<string, ProjectExecution>;
  decideDeliverable: (
    projectId: string,
    deliverableId: string,
    decision: DeliverableDecision,
    note?: string,
  ) => void;
  acceptMilestone: (
    projectId: string,
    milestone: { id: string; name: string; amount: string },
  ) => GeneratedInvoice;
  payInvoice: (projectId: string, invoiceId: string, method?: string) => void;
  postUpdate: (
    projectId: string,
    body: string,
    state: StatusUpdate["state"],
    author?: string,
  ) => void;
};

function patch(
  set: (fn: (state: State) => Partial<State>) => void,
  projectId: string,
  updater: (current: ProjectExecution) => ProjectExecution,
) {
  set((state) => ({
    byProject: {
      ...state.byProject,
      [projectId]: updater(state.byProject[projectId] ?? EMPTY_EXECUTION),
    },
  }));
}

const iso = () => new Date().toISOString();
const dayString = (offsetDays: number) =>
  new Date(Date.now() + offsetDays * 86_400_000).toISOString().slice(0, 10);

export const useProjectExecutionStore = create<State>()(
  persist(
    (set, get) => ({
      byProject: {},

      decideDeliverable: (projectId, deliverableId, decision, note = "") =>
        patch(set, projectId, (current) => ({
          ...current,
          deliverables: {
            ...current.deliverables,
            [deliverableId]: { decision, note, at: iso() },
          },
        })),

      acceptMilestone: (projectId, milestone) => {
        const existing = get().byProject[projectId]?.invoices.find(
          (invoice) => invoice.milestoneId === milestone.id,
        );
        const invoice: GeneratedInvoice =
          existing ??
          {
            id: `INV-${milestone.id.replace(/[^A-Za-z0-9]/g, "").slice(-4).toUpperCase()}-${String(
              Date.now(),
            ).slice(-4)}`,
            milestoneId: milestone.id,
            milestoneName: milestone.name,
            amount: milestone.amount,
            issuedAt: dayString(0),
            due: dayString(14),
            status: "issued",
          };

        patch(set, projectId, (current) => ({
          ...current,
          milestones: { ...current.milestones, [milestone.id]: { accepted: true, at: iso() } },
          invoices: existing ? current.invoices : [invoice, ...current.invoices],
          updates: [
            {
              id: `upd-${Date.now()}`,
              author: "You",
              body: `${milestone.name} accepted. Invoice ${invoice.id} for ${milestone.amount} issued to release the escrowed payment.`,
              state: "completed",
              at: iso(),
            },
            ...current.updates,
          ],
        }));

        return invoice;
      },

      payInvoice: (projectId, invoiceId, method = "Escrow release") =>
        patch(set, projectId, (current) => {
          const invoice = current.invoices.find((item) => item.id === invoiceId);
          if (!invoice || invoice.status === "paid") return current;
          return {
            ...current,
            invoices: current.invoices.map((item) =>
              item.id === invoiceId ? { ...item, status: "paid" as const } : item,
            ),
            payments: [
              {
                id: `PAY-${String(Date.now()).slice(-6)}`,
                invoiceId,
                amount: invoice.amount,
                method,
                at: dayString(0),
              },
              ...current.payments,
            ],
            updates: [
              {
                id: `upd-${Date.now()}`,
                author: "You",
                body: `${invoice.amount} cleared against invoice ${invoiceId} for ${invoice.milestoneName}.`,
                state: "completed",
                at: iso(),
              },
              ...current.updates,
            ],
          };
        }),

      postUpdate: (projectId, body, state, author = "You") =>
        patch(set, projectId, (current) => ({
          ...current,
          updates: [
            { id: `upd-${Date.now()}`, author, body, state, at: iso() },
            ...current.updates,
          ],
        })),
    }),
    { name: "usam-project-execution" },
  ),
);
