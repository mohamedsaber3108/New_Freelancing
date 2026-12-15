/** Deterministic mock data for the shared platform surfaces (Phase 8). */
import type {
  AIMemorySettings,
  CalendarData,
  Conversation,
  ConversationThread,
  DataRoom,
  DocumentsData,
  FinanceOverview,
  FinanceRow,
  NotificationPreferences,
  PlatformContract,
  PlatformNotification,
  PrivacySettings,
  ProfileSettings,
  ReviewSubject,
  SupportData,
  SupportTicket,
  SystemStatus,
  TrustProfile,
} from "@/types/platform";

/* -------------------------------- messaging -------------------------------- */

const conversations: Conversation[] = [
  {
    id: "cnv-1",
    title: "Nadia Rahman — Checkout rebuild",
    kind: "provider",
    participants: [
      { id: "u1", name: "Nadia Rahman", role: "Lead engineer" },
      { id: "me", name: "You", role: "Client" },
    ],
    project: "PRJ-118 Checkout rebuild",
    lastMessage: "Staging is up. Can you review the payment step before Thursday?",
    lastAt: "2026-09-06 17:42",
    unread: 2,
    archived: false,
    mentions: 1,
    attachments: 3,
  },
  {
    id: "cnv-2",
    title: "Northwind squad",
    kind: "team",
    participants: [
      { id: "u2", name: "Karim Haddad", role: "Delivery lead" },
      { id: "u3", name: "Sofia Marin", role: "QA" },
      { id: "me", name: "You", role: "Client" },
    ],
    project: "PRJ-118 Checkout rebuild",
    lastMessage: "QA pass 2 finished — two minor issues logged.",
    lastAt: "2026-09-06 12:10",
    unread: 0,
    archived: false,
    mentions: 0,
    attachments: 5,
  },
  {
    id: "cnv-3",
    title: "Data migration discovery",
    kind: "client",
    participants: [
      { id: "u4", name: "Yara Fouad", role: "Solution architect" },
      { id: "me", name: "You", role: "Client" },
    ],
    project: "REQ-2041 Data migration",
    lastMessage: "Sharing the revised scope after your answers on retention.",
    lastAt: "2026-09-05 09:20",
    unread: 1,
    archived: false,
    mentions: 1,
    attachments: 2,
  },
  {
    id: "cnv-4",
    title: "USAM support — payout question",
    kind: "support",
    participants: [
      { id: "u5", name: "USAM support", role: "Support" },
      { id: "me", name: "You", role: "Client" },
    ],
    lastMessage: "Your payout schedule was updated to weekly.",
    lastAt: "2026-08-29 15:03",
    unread: 0,
    archived: true,
    mentions: 0,
    attachments: 0,
  },
];

const threads: Record<string, ConversationThread> = {
  "cnv-1": {
    conversation: conversations[0]!,
    messages: [
      {
        id: "m1",
        author: "Nadia Rahman",
        authorRole: "Lead engineer",
        at: "2026-09-06 09:12",
        body: "Morning — the new checkout flow is deployed to staging with the saved-card path enabled.",
        mine: false,
        attachments: [{ id: "f1", name: "staging-notes.pdf", size: "220 KB" }],
      },
      {
        id: "m2",
        author: "You",
        authorRole: "Client",
        at: "2026-09-06 10:05",
        body: "Great. Does it cover the 3-D Secure retry we discussed?",
        mine: true,
      },
      {
        id: "m3",
        author: "Nadia Rahman",
        authorRole: "Lead engineer",
        at: "2026-09-06 11:40",
        body: "Yes. Voice note walks through the retry states.",
        mine: false,
        voice: {
          duration: "1:12",
          transcript:
            "The retry runs twice with a short backoff, then falls back to the hosted page. Failures are logged with the reason code.",
        },
      },
      {
        id: "m4",
        author: "Nadia Rahman",
        authorRole: "Lead engineer",
        at: "2026-09-06 17:42",
        body: "@you Staging is up. Can you review the payment step before Thursday?",
        mine: false,
        mention: true,
        attachments: [
          { id: "f2", name: "payment-step.png", size: "1.1 MB" },
          { id: "f3", name: "qa-checklist.csv", size: "18 KB" },
        ],
      },
    ],
    aiSummary: {
      headline: "Staging is ready and waiting on your review of the payment step before Thursday.",
      points: [
        "Checkout flow deployed to staging with saved cards enabled.",
        "3-D Secure retry implemented with two attempts and a hosted fallback.",
        "QA checklist attached for the payment step.",
      ],
      decisions: ["Saved-card path stays in scope for launch."],
      openQuestions: ["Do you want the hosted fallback branded or default?"],
    },
    suggestedReplies: [
      { id: "s1", tone: "Confirm", body: "Reviewing tomorrow morning — I'll leave comments on the payment step by noon." },
      { id: "s2", tone: "Ask", body: "Before I review: is the hosted fallback branded, or is that a follow-up task?" },
      { id: "s3", tone: "Schedule", body: "Can we walk through it together for 20 minutes on Wednesday?" },
    ],
    meetingSlots: [
      { id: "sl1", label: "Wed 9 Sep, 10:00–10:30", at: "2026-09-09T10:00" },
      { id: "sl2", label: "Wed 9 Sep, 15:00–15:30", at: "2026-09-09T15:00" },
      { id: "sl3", label: "Thu 10 Sep, 09:30–10:00", at: "2026-09-10T09:30" },
    ],
  },
  "cnv-2": {
    conversation: conversations[1]!,
    messages: [
      {
        id: "m1",
        author: "Sofia Marin",
        authorRole: "QA",
        at: "2026-09-06 12:10",
        body: "QA pass 2 finished — two minor issues logged, nothing blocking.",
        mine: false,
        attachments: [{ id: "f4", name: "qa-pass-2.pdf", size: "340 KB" }],
      },
      {
        id: "m2",
        author: "Karim Haddad",
        authorRole: "Delivery lead",
        at: "2026-09-06 12:20",
        body: "Both are queued for the Monday build.",
        mine: false,
      },
    ],
    aiSummary: {
      headline: "QA is clear of blockers; two minor issues are scheduled for Monday.",
      points: ["QA pass 2 complete.", "Two minor issues logged.", "Fixes planned for the Monday build."],
      decisions: ["Launch date unchanged."],
      openQuestions: [],
    },
    suggestedReplies: [
      { id: "s1", tone: "Acknowledge", body: "Thanks both — Monday works for the two fixes." },
      { id: "s2", tone: "Ask", body: "Can you share the severity rating on each of the two issues?" },
    ],
    meetingSlots: [{ id: "sl1", label: "Mon 14 Sep, 11:00–11:30", at: "2026-09-14T11:00" }],
  },
  "cnv-3": {
    conversation: conversations[2]!,
    messages: [
      {
        id: "m1",
        author: "Yara Fouad",
        authorRole: "Solution architect",
        at: "2026-09-05 09:20",
        body: "@you Sharing the revised scope after your answers on retention.",
        mine: false,
        mention: true,
        attachments: [{ id: "f5", name: "scope-v2.pdf", size: "512 KB" }],
      },
    ],
    aiSummary: {
      headline: "A revised migration scope is waiting for your sign-off.",
      points: ["Retention answers folded into scope v2.", "No change to the estimate yet."],
      decisions: [],
      openQuestions: ["Do you accept scope v2 as the basis for pricing?"],
    },
    suggestedReplies: [
      { id: "s1", tone: "Confirm", body: "Scope v2 looks right — please price it on that basis." },
      { id: "s2", tone: "Ask", body: "What changes in the estimate if we keep seven years of history instead of three?" },
    ],
    meetingSlots: [{ id: "sl1", label: "Tue 8 Sep, 13:00–13:45", at: "2026-09-08T13:00" }],
  },
  "cnv-4": {
    conversation: conversations[3]!,
    messages: [
      {
        id: "m1",
        author: "USAM support",
        authorRole: "Support",
        at: "2026-08-29 15:03",
        body: "Your payout schedule was updated to weekly. Nothing else is needed from you.",
        mine: false,
      },
    ],
    aiSummary: {
      headline: "Resolved: payout schedule changed to weekly.",
      points: ["Change applied on 29 August."],
      decisions: ["Weekly payouts."],
      openQuestions: [],
    },
    suggestedReplies: [{ id: "s1", tone: "Close", body: "Thanks — nothing further needed." }],
    meetingSlots: [],
  },
};

/* ------------------------------ notifications ------------------------------ */

const notifications: PlatformNotification[] = [
  {
    id: "n1",
    category: "messages",
    title: "Nadia Rahman mentioned you",
    body: "Staging is up. Can you review the payment step before Thursday?",
    at: "2026-09-06 17:42",
    read: false,
    archived: false,
    important: true,
  },
  {
    id: "n2",
    category: "approvals",
    title: "Change request CR-04 needs your decision",
    body: "Adds analytics events. +3 days, +$2,400.",
    at: "2026-09-06 14:02",
    read: false,
    archived: false,
    important: true,
  },
  {
    id: "n3",
    category: "payments",
    title: "Milestone 2 escrow released",
    body: "$8,500 released to Northwind squad after your acceptance.",
    at: "2026-09-05 18:20",
    read: true,
    archived: false,
    important: false,
  },
  {
    id: "n4",
    category: "projects",
    title: "Milestone 3 is at risk",
    body: "AI monitoring flagged a two-day slip on the QA dependency.",
    at: "2026-09-05 08:00",
    read: false,
    archived: false,
    important: true,
  },
  {
    id: "n5",
    category: "matches",
    title: "3 new matches for REQ-2041",
    body: "Two specialists and one squad match your migration brief.",
    at: "2026-09-04 16:35",
    read: true,
    archived: false,
    important: false,
  },
  {
    id: "n6",
    category: "opportunities",
    title: "An invitation matches your availability",
    body: "Retainer, 15 hours a week, starting October.",
    at: "2026-09-04 09:10",
    read: true,
    archived: false,
    important: false,
  },
  {
    id: "n7",
    category: "contracts",
    title: "Contract CTR-2210 was signed",
    body: "Both parties signed. The engagement is now active.",
    at: "2026-09-03 11:47",
    read: true,
    archived: false,
    important: false,
  },
  {
    id: "n8",
    category: "security",
    title: "New sign-in from Cairo",
    body: "Chrome on macOS. If this wasn't you, secure your account now.",
    at: "2026-09-02 21:15",
    read: false,
    archived: false,
    important: true,
  },
  {
    id: "n9",
    category: "system",
    title: "Scheduled maintenance on 12 September",
    body: "Payments will be read-only for 30 minutes at 02:00 UTC.",
    at: "2026-09-01 10:00",
    read: true,
    archived: false,
    important: false,
  },
  {
    id: "n10",
    category: "ai",
    title: "Weekly AI project digest is ready",
    body: "Two risks, one blocked dependency and three recommended actions.",
    at: "2026-08-31 07:00",
    read: true,
    archived: true,
    important: false,
  },
];

const notificationPreferences: NotificationPreferences = {
  channels: [
    { category: "messages", email: true, push: true, inApp: true, sms: false },
    { category: "projects", email: true, push: true, inApp: true, sms: false },
    { category: "payments", email: true, push: false, inApp: true, sms: true },
    { category: "approvals", email: true, push: true, inApp: true, sms: false },
    { category: "opportunities", email: false, push: true, inApp: true, sms: false },
    { category: "matches", email: false, push: true, inApp: true, sms: false },
    { category: "contracts", email: true, push: false, inApp: true, sms: false },
    { category: "security", email: true, push: true, inApp: true, sms: true },
    { category: "system", email: false, push: false, inApp: true, sms: false },
    { category: "ai", email: false, push: false, inApp: true, sms: false },
  ],
  digest: "daily",
  quietHours: { enabled: true, from: "21:00", to: "07:30", timezone: "Africa/Cairo" },
};

/* --------------------------------- calendar -------------------------------- */

const calendar: CalendarData = {
  month: "September 2026",
  today: "2026-09-06",
  events: [
    {
      id: "e1",
      title: "Payment step walkthrough",
      kind: "meeting",
      date: "2026-09-09",
      start: "10:00",
      end: "10:30",
      project: "PRJ-118 Checkout rebuild",
      attendees: ["Nadia Rahman", "You"],
      location: "Video call",
      note: "Review the 3-D Secure retry and the hosted fallback.",
    },
    {
      id: "e2",
      title: "Milestone 3 due",
      kind: "milestone",
      date: "2026-09-12",
      start: "17:00",
      end: "17:00",
      project: "PRJ-118 Checkout rebuild",
      attendees: ["Northwind squad"],
      location: "—",
      note: "Payment orchestration complete and QA signed off.",
    },
    {
      id: "e3",
      title: "Scope v2 decision deadline",
      kind: "deadline",
      date: "2026-09-08",
      start: "12:00",
      end: "12:00",
      project: "REQ-2041 Data migration",
      attendees: ["You"],
      location: "—",
      note: "Pricing cannot start until scope v2 is accepted.",
    },
    {
      id: "e4",
      title: "Consultation — data retention",
      kind: "booking",
      date: "2026-09-10",
      start: "13:00",
      end: "13:45",
      project: "REQ-2041 Data migration",
      attendees: ["Yara Fouad", "You"],
      location: "Video call",
      note: "Paid 45-minute diagnosis session.",
    },
    {
      id: "e5",
      title: "Weekly delivery review",
      kind: "meeting",
      date: "2026-09-14",
      start: "11:00",
      end: "11:30",
      project: "PRJ-118 Checkout rebuild",
      attendees: ["Karim Haddad", "Sofia Marin", "You"],
      location: "Video call",
      note: "Standing review of progress, risks and next milestone.",
    },
    {
      id: "e6",
      title: "Focus block — no meetings",
      kind: "availability",
      date: "2026-09-11",
      start: "09:00",
      end: "13:00",
      attendees: ["You"],
      location: "—",
      note: "Blocked in your working hours.",
    },
  ],
  availability: [
    { day: "Monday", hours: "09:00 – 17:00", status: "open" },
    { day: "Tuesday", hours: "09:00 – 17:00", status: "limited" },
    { day: "Wednesday", hours: "09:00 – 17:00", status: "open" },
    { day: "Thursday", hours: "13:00 – 17:00", status: "limited" },
    { day: "Friday", hours: "—", status: "blocked" },
  ],
  bookings: [
    { id: "b1", title: "Data retention consultation", with: "Yara Fouad", at: "2026-09-10 13:00", status: "confirmed" },
    { id: "b2", title: "Discovery call", with: "Omar Zaki", at: "2026-09-17 15:30", status: "pending" },
  ],
};

/* -------------------------------- documents -------------------------------- */

const documents: DocumentsData = {
  folders: [
    { id: "fl1", name: "Contracts", count: 4 },
    { id: "fl2", name: "Project PRJ-118", count: 6 },
    { id: "fl3", name: "Finance", count: 5 },
    { id: "fl4", name: "Discovery", count: 3 },
  ],
  tags: ["contract", "invoice", "scope", "qa", "design", "confidential"],
  files: [
    {
      id: "doc1",
      name: "Checkout rebuild — statement of work.pdf",
      folder: "Contracts",
      type: "PDF",
      size: "480 KB",
      tags: ["contract", "scope"],
      owner: "USAM contracts",
      updatedAt: "2026-09-03",
      versions: [
        { id: "v3", label: "v3 — signed", at: "2026-09-03", author: "USAM contracts", note: "Both parties signed." },
        { id: "v2", label: "v2 — review", at: "2026-09-01", author: "Nadia Rahman", note: "Payment terms adjusted." },
        { id: "v1", label: "v1 — draft", at: "2026-08-28", author: "You", note: "Initial draft from the accepted quote." },
      ],
      permissions: [
        { role: "You", access: "owner" },
        { role: "Provider", access: "view" },
        { role: "Finance", access: "comment" },
      ],
      activity: [
        { id: "a1", at: "2026-09-03 14:02", actor: "Nadia Rahman", action: "signed the document" },
        { id: "a2", at: "2026-09-03 11:20", actor: "You", action: "signed the document" },
      ],
      restricted: false,
      previewText:
        "This statement of work covers the rebuild of the checkout experience, including payment orchestration, saved cards and 3-D Secure retries.",
    },
    {
      id: "doc2",
      name: "QA pass 2 report.pdf",
      folder: "Project PRJ-118",
      type: "PDF",
      size: "340 KB",
      tags: ["qa"],
      owner: "Sofia Marin",
      updatedAt: "2026-09-06",
      versions: [{ id: "v1", label: "v1", at: "2026-09-06", author: "Sofia Marin", note: "Two minor issues logged." }],
      permissions: [
        { role: "You", access: "view" },
        { role: "Provider", access: "owner" },
      ],
      activity: [{ id: "a1", at: "2026-09-06 12:10", actor: "Sofia Marin", action: "uploaded a new file" }],
      restricted: false,
      previewText: "Two minor issues found: a truncated error label and a slow first render on the saved-card list.",
    },
    {
      id: "doc3",
      name: "Customer data mapping.xlsx",
      folder: "Discovery",
      type: "Spreadsheet",
      size: "1.4 MB",
      tags: ["confidential", "scope"],
      owner: "Yara Fouad",
      updatedAt: "2026-09-05",
      versions: [
        { id: "v2", label: "v2", at: "2026-09-05", author: "Yara Fouad", note: "Retention columns added." },
        { id: "v1", label: "v1", at: "2026-09-02", author: "Yara Fouad", note: "First mapping pass." },
      ],
      permissions: [
        { role: "You", access: "owner" },
        { role: "Solution architect", access: "edit" },
      ],
      activity: [{ id: "a1", at: "2026-09-05 09:20", actor: "Yara Fouad", action: "uploaded version 2" }],
      restricted: true,
      previewText: "Field-level mapping between the legacy CRM and the target schema, including retention rules.",
    },
    {
      id: "doc4",
      name: "Invoice INV-3391.pdf",
      folder: "Finance",
      type: "PDF",
      size: "96 KB",
      tags: ["invoice"],
      owner: "USAM billing",
      updatedAt: "2026-09-01",
      versions: [{ id: "v1", label: "v1", at: "2026-09-01", author: "USAM billing", note: "Issued." }],
      permissions: [
        { role: "You", access: "owner" },
        { role: "Finance", access: "view" },
      ],
      activity: [{ id: "a1", at: "2026-09-01 08:00", actor: "USAM billing", action: "issued the invoice" }],
      restricted: false,
      previewText: "Milestone 2 — payment orchestration. Amount due $8,500. Net 14.",
    },
  ],
};

const dataRoom: DataRoom = {
  id: "room-118",
  project: "PRJ-118 Checkout rebuild",
  status: "active",
  expiresAt: "2026-12-31",
  downloadControl: "watermarked",
  files: [
    { id: "dr1", name: "Production incident log.csv", classification: "Restricted", size: "220 KB" },
    { id: "dr2", name: "Payment provider contract.pdf", classification: "Confidential", size: "1.1 MB" },
    { id: "dr3", name: "Customer data mapping.xlsx", classification: "Restricted", size: "1.4 MB" },
  ],
  roles: [
    { role: "Owner", access: "Full access, can invite and revoke", members: 1 },
    { role: "Provider lead", access: "View and download watermarked copies", members: 1 },
    { role: "Provider team", access: "View only, no download", members: 4 },
    { role: "Auditor", access: "View only, access logged", members: 2 },
  ],
  accessLog: [
    { id: "l1", at: "2026-09-06 16:40", actor: "Nadia Rahman", action: "viewed", file: "Payment provider contract.pdf" },
    { id: "l2", at: "2026-09-05 10:12", actor: "Sofia Marin", action: "download blocked", file: "Production incident log.csv" },
    { id: "l3", at: "2026-09-04 09:05", actor: "You", action: "granted access to Auditor", file: "—" },
  ],
};

/* --------------------------------- finance --------------------------------- */

const financeOverview: FinanceOverview = {
  balance: "$24,180",
  pending: "$8,500",
  paid: "$61,320",
  fees: "$2,145",
  credits: "$400",
  nextPayout: "12 September 2026",
  currency: "USD",
  breakdown: [
    { label: "In escrow", value: "$12,000", hint: "Held against milestones 3 and 4" },
    { label: "Awaiting acceptance", value: "$8,500", hint: "Milestone 2 in review" },
    { label: "Available", value: "$3,680", hint: "Ready for payout" },
    { label: "Platform fees YTD", value: "$2,145", hint: "3.5% of settled volume" },
  ],
};

const invoices: FinanceRow[] = [
  { id: "inv1", reference: "INV-3391", counterparty: "Northwind squad", description: "Milestone 2 — payment orchestration", amount: "$8,500", status: "due", date: "2026-09-15" },
  { id: "inv2", reference: "INV-3364", counterparty: "Northwind squad", description: "Milestone 1 — discovery and design", amount: "$6,200", status: "paid", date: "2026-08-18" },
  { id: "inv3", reference: "INV-3320", counterparty: "Yara Fouad", description: "Data retention consultation", amount: "$450", status: "paid", date: "2026-08-04" },
  { id: "inv4", reference: "INV-3402", counterparty: "Meridian Labs", description: "Retainer — September", amount: "$4,000", status: "draft", date: "2026-09-30" },
];

const payments: FinanceRow[] = [
  { id: "pay1", reference: "PAY-9921", counterparty: "Northwind squad", description: "Milestone 1 release", amount: "$6,200", status: "settled", date: "2026-08-19", method: "Visa •••• 4242" },
  { id: "pay2", reference: "PAY-9877", counterparty: "Yara Fouad", description: "Consultation booking", amount: "$450", status: "settled", date: "2026-08-04", method: "Visa •••• 4242" },
  { id: "pay3", reference: "PAY-9990", counterparty: "Northwind squad", description: "Milestone 3 escrow funding", amount: "$12,000", status: "held in escrow", date: "2026-09-02", method: "Bank transfer" },
];

const payouts: FinanceRow[] = [
  { id: "po1", reference: "PO-4410", counterparty: "Your bank •••• 8891", description: "Weekly payout", amount: "$3,680", status: "scheduled", date: "2026-09-12", method: "Bank transfer" },
  { id: "po2", reference: "PO-4388", counterparty: "Your bank •••• 8891", description: "Weekly payout", amount: "$5,140", status: "paid", date: "2026-09-05", method: "Bank transfer" },
  { id: "po3", reference: "PO-4361", counterparty: "Your bank •••• 8891", description: "Weekly payout", amount: "$2,900", status: "paid", date: "2026-08-29", method: "Bank transfer" },
];

const refunds: FinanceRow[] = [
  { id: "rf1", reference: "REF-221", counterparty: "Yara Fouad", description: "Cancelled consultation, outside 24 hours", amount: "$450", status: "refunded", date: "2026-07-21", method: "Visa •••• 4242" },
  { id: "rf2", reference: "REF-234", counterparty: "Northwind squad", description: "Partial refund after scope reduction", amount: "$1,100", status: "processing", date: "2026-09-04", method: "Original method" },
];

const credits: FinanceRow[] = [
  { id: "cr1", reference: "CRD-77", counterparty: "USAM", description: "Service credit — delayed match", amount: "$250", status: "available", date: "2026-08-12" },
  { id: "cr2", reference: "CRD-81", counterparty: "USAM", description: "Referral credit", amount: "$150", status: "available", date: "2026-08-30" },
  { id: "cr3", reference: "CRD-62", counterparty: "USAM", description: "Applied to INV-3364", amount: "$100", status: "used", date: "2026-08-18" },
];

const history: FinanceRow[] = [
  ...payments,
  ...payouts,
  ...refunds,
  { id: "fee1", reference: "FEE-1201", counterparty: "USAM", description: "Platform fee — August", amount: "$742", status: "charged", date: "2026-08-31", method: "Balance" },
];

/* -------------------------------- contracts -------------------------------- */

const contracts: PlatformContract[] = [
  {
    id: "CTR-2210",
    title: "Checkout rebuild — fixed scope",
    counterparty: "Northwind squad",
    status: "active",
    type: "Milestone contract",
    value: "$34,500",
    startsAt: "2026-08-15",
    endsAt: "2026-11-15",
    updatedAt: "2026-09-06",
    scope: [
      "Rebuild checkout with saved cards and 3-D Secure retries",
      "Payment orchestration across two providers",
      "QA, accessibility pass and launch support for 14 days",
    ],
    milestones: [
      { id: "m1", name: "Discovery and design", amount: "$6,200", due: "2026-08-28", status: "paid" },
      { id: "m2", name: "Payment orchestration", amount: "$8,500", due: "2026-09-15", status: "in review" },
      { id: "m3", name: "Checkout build", amount: "$12,000", due: "2026-10-10", status: "funded" },
      { id: "m4", name: "Launch and handover", amount: "$7,800", due: "2026-11-10", status: "unfunded" },
    ],
    terms: [
      { label: "Payment", value: "Milestone escrow, released on acceptance" },
      { label: "Revisions", value: "Two rounds per deliverable" },
      { label: "IP", value: "Transfers to the client on final payment" },
      { label: "Confidentiality", value: "Mutual, three years" },
      { label: "Termination", value: "14 days' notice, work delivered to date is payable" },
    ],
    signatures: [
      { party: "Client", name: "You", status: "signed", at: "2026-08-14" },
      { party: "Provider", name: "Karim Haddad", status: "signed", at: "2026-08-15" },
    ],
    documents: [
      { id: "d1", name: "Statement of work v3.pdf", at: "2026-09-03" },
      { id: "d2", name: "Mutual NDA.pdf", at: "2026-08-12" },
    ],
  },
  {
    id: "CTR-2245",
    title: "Data migration — discovery phase",
    counterparty: "Yara Fouad",
    status: "review",
    type: "Fixed price",
    value: "$4,900",
    startsAt: "2026-09-15",
    endsAt: "2026-10-15",
    updatedAt: "2026-09-05",
    scope: ["Field mapping and retention policy", "Migration runbook", "Dry-run against a staging copy"],
    milestones: [{ id: "m1", name: "Runbook delivered", amount: "$4,900", due: "2026-10-10", status: "unfunded" }],
    terms: [
      { label: "Payment", value: "Single milestone on acceptance" },
      { label: "Revisions", value: "One round" },
      { label: "Confidentiality", value: "Mutual, three years" },
    ],
    signatures: [
      { party: "Client", name: "You", status: "pending", at: "—" },
      { party: "Provider", name: "Yara Fouad", status: "signed", at: "2026-09-05" },
    ],
    documents: [{ id: "d1", name: "Scope v2.pdf", at: "2026-09-05" }],
  },
  {
    id: "CTR-2188",
    title: "Design system retainer",
    counterparty: "Meridian Labs",
    status: "completed",
    type: "Retainer",
    value: "$24,000",
    startsAt: "2026-01-05",
    endsAt: "2026-07-05",
    updatedAt: "2026-07-06",
    scope: ["40 hours a month of design system work", "Quarterly accessibility audit"],
    milestones: [{ id: "m1", name: "Six monthly cycles", amount: "$24,000", due: "2026-07-05", status: "paid" }],
    terms: [
      { label: "Payment", value: "Monthly in advance" },
      { label: "Notice", value: "30 days" },
    ],
    signatures: [
      { party: "Client", name: "You", status: "signed", at: "2026-01-04" },
      { party: "Provider", name: "Lena Ortiz", status: "signed", at: "2026-01-04" },
    ],
    documents: [{ id: "d1", name: "Retainer agreement.pdf", at: "2026-01-04" }],
  },
  {
    id: "CTR-2301",
    title: "Analytics instrumentation",
    counterparty: "Omar Zaki",
    status: "draft",
    type: "Hourly",
    value: "Est. $3,200",
    startsAt: "2026-09-20",
    endsAt: "2026-10-20",
    updatedAt: "2026-09-06",
    scope: ["Event taxonomy", "Instrumentation of the checkout funnel"],
    milestones: [],
    terms: [{ label: "Payment", value: "Weekly, against approved hours" }],
    signatures: [
      { party: "Client", name: "You", status: "not sent", at: "—" },
      { party: "Provider", name: "Omar Zaki", status: "not sent", at: "—" },
    ],
    documents: [],
  },
  {
    id: "CTR-2140",
    title: "Brand refresh",
    counterparty: "Studio Kalb",
    status: "cancelled",
    type: "Fixed price",
    value: "$9,000",
    startsAt: "2026-05-01",
    endsAt: "2026-06-15",
    updatedAt: "2026-05-12",
    scope: ["Logo refresh", "Brand guidelines"],
    milestones: [],
    terms: [{ label: "Cancellation", value: "Cancelled before funding, no fees charged" }],
    signatures: [
      { party: "Client", name: "You", status: "signed", at: "2026-04-30" },
      { party: "Provider", name: "Studio Kalb", status: "cancelled", at: "2026-05-12" },
    ],
    documents: [],
  },
  {
    id: "CTR-2099",
    title: "Security review",
    counterparty: "Auditio",
    status: "expired",
    type: "Fixed price",
    value: "$5,400",
    startsAt: "2026-02-01",
    endsAt: "2026-03-15",
    updatedAt: "2026-03-16",
    scope: ["Application security review", "Remediation plan"],
    milestones: [],
    terms: [{ label: "Expiry", value: "Offer expired before signature" }],
    signatures: [
      { party: "Client", name: "You", status: "not signed", at: "—" },
      { party: "Provider", name: "Auditio", status: "signed", at: "2026-02-20" },
    ],
    documents: [],
  },
  {
    id: "CTR-2277",
    title: "Support retainer — Q4",
    counterparty: "Northwind squad",
    status: "sent",
    type: "Retainer",
    value: "$18,000",
    startsAt: "2026-10-01",
    endsAt: "2026-12-31",
    updatedAt: "2026-09-06",
    scope: ["20 hours a week of support and iteration", "Same-day response on production incidents"],
    milestones: [],
    terms: [
      { label: "Payment", value: "Monthly in advance" },
      { label: "Notice", value: "30 days" },
    ],
    signatures: [
      { party: "Client", name: "You", status: "pending", at: "—" },
      { party: "Provider", name: "Karim Haddad", status: "pending", at: "—" },
    ],
    documents: [{ id: "d1", name: "Retainer draft.pdf", at: "2026-09-06" }],
  },
  {
    id: "CTR-2251",
    title: "Accessibility audit",
    counterparty: "Sofia Marin",
    status: "signed",
    type: "Fixed price",
    value: "$2,600",
    startsAt: "2026-09-20",
    endsAt: "2026-10-05",
    updatedAt: "2026-09-04",
    scope: ["WCAG 2.2 AA audit of the checkout flow", "Prioritised remediation list"],
    milestones: [{ id: "m1", name: "Audit report", amount: "$2,600", due: "2026-10-05", status: "unfunded" }],
    terms: [{ label: "Payment", value: "On acceptance of the report" }],
    signatures: [
      { party: "Client", name: "You", status: "signed", at: "2026-09-04" },
      { party: "Provider", name: "Sofia Marin", status: "signed", at: "2026-09-04" },
    ],
    documents: [{ id: "d1", name: "Audit agreement.pdf", at: "2026-09-04" }],
  },
];

/* ---------------------------------- trust ---------------------------------- */

const trust: TrustProfile = {
  score: 82,
  tier: "Verified professional",
  explanation:
    "Your score comes from completed verifications, delivery history and accepted outcomes. Adding company verification is the fastest way to raise it.",
  factors: [
    { label: "Verifications completed", value: "4 of 5", weight: "35%" },
    { label: "Accepted outcomes", value: "11 of 12", weight: "25%" },
    { label: "On-time delivery", value: "94%", weight: "20%" },
    { label: "Dispute history", value: "None in 24 months", weight: "10%" },
    { label: "Response time", value: "Under 3 hours", weight: "10%" },
  ],
  tracks: [
    {
      id: "identity",
      name: "Identity",
      description: "Government ID and a liveness check confirm you are a real, unique person.",
      status: "verified",
      completedAt: "2026-03-11",
      requirements: [
        { label: "Government ID uploaded", done: true },
        { label: "Liveness check passed", done: true },
      ],
    },
    {
      id: "professional",
      name: "Professional background",
      description: "Employment and education history checked against public and provided records.",
      status: "verified",
      completedAt: "2026-04-02",
      requirements: [
        { label: "Work history submitted", done: true },
        { label: "Two references confirmed", done: true },
      ],
    },
    {
      id: "skill",
      name: "Skill assessment",
      description: "Practical assessment and portfolio review by a domain reviewer.",
      status: "in_review",
      requirements: [
        { label: "Practical task submitted", done: true },
        { label: "Reviewer scoring", done: false },
      ],
    },
    {
      id: "company",
      name: "Company",
      description: "Registration number, trading address and authorised signatory.",
      status: "action_required",
      requirements: [
        { label: "Registration certificate", done: true },
        { label: "Proof of trading address", done: false },
        { label: "Signatory confirmation", done: false },
      ],
    },
    {
      id: "payment",
      name: "Payment",
      description: "Verified payout account and tax details so money can move safely.",
      status: "verified",
      completedAt: "2026-03-14",
      requirements: [
        { label: "Bank account verified", done: true },
        { label: "Tax details on file", done: true },
      ],
    },
  ],
};

/* --------------------------------- reviews --------------------------------- */

const reviewSubjects: ReviewSubject[] = [
  {
    id: "rv1",
    project: "PRJ-118 Checkout rebuild — milestone 2",
    counterparty: "Northwind squad",
    role: "Provider team",
    completedAt: "2026-09-05",
    outcome: "Payment orchestration accepted, checkout errors down 38%",
  },
  {
    id: "rv2",
    project: "Data retention consultation",
    counterparty: "Yara Fouad",
    role: "Consultant",
    completedAt: "2026-08-04",
    outcome: "Retention policy agreed and documented",
  },
];

/* --------------------------------- support --------------------------------- */

const support: SupportData = {
  articles: [
    {
      id: "art1",
      title: "How milestone escrow works",
      category: "Payments",
      excerpt: "Money moves into escrow when you fund a milestone, and only leaves when you accept the work.",
      body:
        "Funding a milestone moves the amount into escrow. The provider can see it is funded, which is what lets work start. When you accept the deliverable, the amount is released. If you reject and cannot agree, a dispute freezes the funds until it is resolved.",
    },
    {
      id: "art2",
      title: "What the AI discovery step does with your brief",
      category: "AI",
      excerpt: "Your problem is turned into a structured scope, then routed to the right kind of engagement.",
      body:
        "The discovery step asks clarifying questions, produces a structured scope with assumptions and exclusions, and recommends whether you need a person, a service, a team or a managed outcome. You can edit everything before anything is priced.",
    },
    {
      id: "art3",
      title: "Changing scope safely mid-project",
      category: "Projects",
      excerpt: "Every scope change is a written change request with timeline and budget impact.",
      body:
        "Raise a change request from the project workspace. It states the original scope, the requested change, the timeline impact and the budget impact. Nothing changes until both sides approve it.",
    },
    {
      id: "art4",
      title: "Getting verified",
      category: "Trust",
      excerpt: "Identity, professional, skill, company and payment verification each raise your trust score.",
      body:
        "Each verification track is independent. Identity and payment are required to receive money. Skill and company verification are optional but raise how often you appear in matches.",
    },
    {
      id: "art5",
      title: "Payouts and payout schedules",
      category: "Payments",
      excerpt: "Choose weekly or monthly payouts to a verified account.",
      body:
        "Payouts run on your chosen schedule to a verified bank account. Available balance excludes anything still in escrow or awaiting acceptance.",
    },
  ],
  faqs: [
    { id: "faq1", question: "Can I talk to someone before I commit any money?", answer: "Yes. Discovery, matching and quotes are free. Nothing is charged until you fund a milestone or book a paid consultation." },
    { id: "faq2", question: "What happens if the work is late?", answer: "AI monitoring flags the slip, you and the provider get a timeline warning, and you can raise a change request or a dispute if it is not resolved." },
    { id: "faq3", question: "Who owns the work?", answer: "Unless your contract says otherwise, intellectual property transfers to you on final payment." },
    { id: "faq4", question: "How do refunds work?", answer: "Unstarted, funded work is refundable in full. Partially delivered work is settled against what was accepted." },
    { id: "faq5", question: "Can I keep working with the same provider?", answer: "Yes — rehire or convert the engagement into a retainer from the project workspace." },
  ],
  tickets: [
    {
      id: "TCK-4471",
      subject: "Payout arrived short by the platform fee",
      category: "Payments",
      status: "in_progress",
      priority: "high",
      createdAt: "2026-09-04",
      updatedAt: "2026-09-06",
      resolution: "Under review by the payments team.",
      messages: [
        { id: "t1", author: "You", at: "2026-09-04 09:12", body: "My weekly payout was $742 lower than expected." },
        { id: "t2", author: "USAM support", at: "2026-09-04 11:30", body: "Thanks — that matches the August platform fee. We're confirming whether it was double-counted." },
        { id: "t3", author: "USAM support", at: "2026-09-06 08:15", body: "Payments has the case. We'll confirm within one business day." },
      ],
    },
    {
      id: "TCK-4402",
      subject: "Cannot upload to the project data room",
      category: "Documents",
      status: "resolved",
      priority: "normal",
      createdAt: "2026-08-21",
      updatedAt: "2026-08-22",
      resolution: "Your role was view-only. The project owner upgraded you to contributor.",
      messages: [
        { id: "t1", author: "You", at: "2026-08-21 14:02", body: "Upload button is greyed out in the data room." },
        { id: "t2", author: "USAM support", at: "2026-08-22 09:40", body: "Your data room role was view-only. The owner has upgraded you — please try again." },
      ],
    },
  ],
};

/* --------------------------------- settings -------------------------------- */

const profileSettings: ProfileSettings = {
  fullName: "Abdelrahman Mahmoud",
  headline: "Product owner — payments and growth",
  bio: "I run payment and checkout initiatives, working with specialist teams from discovery through to verified outcomes.",
  avatarUrl: "",
  skills: ["Product strategy", "Payments", "Experimentation", "Stakeholder management"],
  languages: [
    { name: "Arabic", level: "Native" },
    { name: "English", level: "Fluent" },
  ],
  location: "Cairo, Egypt",
  timezone: "Africa/Cairo (UTC+3)",
  pronouns: "he/him",
};

const privacySettings: PrivacySettings = {
  profileVisibility: "clients_only",
  searchIndexing: false,
  showEarnings: false,
  dataPermissions: [
    { id: "dp1", label: "Share delivery history with matched providers", description: "Providers see how you have worked in the past before quoting.", enabled: true },
    { id: "dp2", label: "Use my projects to improve matching", description: "Anonymised project shapes help the router recommend better routes.", enabled: true },
    { id: "dp3", label: "Share company details with vendors", description: "Legal entity and billing address are shared at contract stage only.", enabled: false },
  ],
  portfolioPermissions: [
    { id: "pp1", label: "Allow providers to cite this project publicly", description: "Named case studies require your approval each time.", enabled: false },
    { id: "pp2", label: "Allow anonymised outcome metrics", description: "For example: reduced checkout errors by 38% for a regional retailer.", enabled: true },
  ],
};

const aiMemory: AIMemorySettings = {
  enabled: true,
  scopes: [
    { id: "project", label: "Project memory", description: "Decisions, scope changes and risks from your projects.", enabled: true, retention: "24 months", items: 148 },
    { id: "profile", label: "Profile memory", description: "Your role, preferences and how you like work delivered.", enabled: true, retention: "Until you delete it", items: 22 },
    { id: "client", label: "Client memory", description: "Context about the organisations you work with.", enabled: false, retention: "12 months", items: 0 },
    { id: "portfolio", label: "Portfolio evidence", description: "Accepted outcomes used as proof of work.", enabled: true, retention: "Permanent unless removed", items: 11 },
  ],
  access: [
    { id: "ac1", label: "Discovery assistant", description: "Can read project and profile memory when scoping new work.", enabled: true },
    { id: "ac2", label: "AI project manager", description: "Can read project memory to predict risk and delays.", enabled: true },
    { id: "ac3", label: "Matching engine", description: "Can read profile memory to rank providers.", enabled: true },
    { id: "ac4", label: "Suggested replies", description: "Can read the conversation you are viewing.", enabled: true },
  ],
  recentMemories: [
    { id: "mem1", scope: "Project memory", summary: "Saved-card path must ship with the first release.", at: "2026-09-03" },
    { id: "mem2", scope: "Profile memory", summary: "Prefers fixed-scope milestones over hourly work.", at: "2026-08-28" },
    { id: "mem3", scope: "Portfolio evidence", summary: "Checkout errors reduced by 38% after milestone 2.", at: "2026-09-05" },
  ],
};

/* ---------------------------------- status --------------------------------- */

const systemStatus: SystemStatus = {
  overall: "degraded",
  updatedAt: "2026-09-06 18:00 UTC",
  services: [
    { id: "s1", name: "Web application", state: "operational", uptime: "99.99%" },
    { id: "s2", name: "AI discovery", state: "degraded", uptime: "99.62%" },
    { id: "s3", name: "Matching engine", state: "operational", uptime: "99.95%" },
    { id: "s4", name: "Payments and escrow", state: "operational", uptime: "100%" },
    { id: "s5", name: "Messaging", state: "operational", uptime: "99.98%" },
    { id: "s6", name: "Documents and data rooms", state: "operational", uptime: "99.97%" },
    { id: "s7", name: "Notifications", state: "operational", uptime: "99.90%" },
    { id: "s8", name: "Reporting", state: "operational", uptime: "99.93%" },
  ],
  incidents: [
    {
      id: "inc-221",
      title: "Slower AI discovery responses",
      state: "monitoring",
      startedAt: "2026-09-06 15:20 UTC",
      impact: "Scoping answers may take up to 40 seconds. No data is affected.",
      updates: [
        { at: "2026-09-06 17:45 UTC", body: "Capacity added. Response times are returning to normal; we are monitoring." },
        { at: "2026-09-06 15:35 UTC", body: "Cause identified as a queue backlog on the scoping workers." },
        { at: "2026-09-06 15:20 UTC", body: "We are investigating slower responses in AI discovery." },
      ],
    },
    {
      id: "inc-218",
      title: "Delayed notification emails",
      state: "resolved",
      startedAt: "2026-08-30 07:10 UTC",
      impact: "Email notifications were delayed by up to two hours. In-app notifications were unaffected.",
      updates: [
        { at: "2026-08-30 10:02 UTC", body: "Backlog cleared and all delayed emails delivered." },
        { at: "2026-08-30 07:10 UTC", body: "Investigating a delay in outbound email." },
      ],
    },
  ],
  maintenance: [
    { id: "mt1", title: "Payments database upgrade", window: "12 September 2026, 02:00–02:30 UTC", impact: "Payments and payouts are read-only for 30 minutes." },
    { id: "mt2", title: "Search reindex", window: "20 September 2026, 03:00–04:00 UTC", impact: "Search results may be up to an hour stale." },
  ],
};

/* --------------------------------- handler --------------------------------- */

let notificationState = notifications.map((item) => ({ ...item }));
let prefsState: NotificationPreferences = JSON.parse(JSON.stringify(notificationPreferences));
let privacyState: PrivacySettings = JSON.parse(JSON.stringify(privacySettings));
let memoryState: AIMemorySettings = JSON.parse(JSON.stringify(aiMemory));
let profileState: ProfileSettings = JSON.parse(JSON.stringify(profileSettings));
let ticketState = support.tickets.map((ticket) => ({ ...ticket }));
let ticketCounter = 4500;

const list = <T,>(results: T[]) => ({ count: results.length, next: null, previous: null, results });

export function platformHandler(
  resource: string,
  id: string | undefined,
  body: Record<string, unknown>,
): unknown {
  switch (resource) {
    case "conversations":
      return list(conversations);
    case "thread": {
      const thread = threads[id ?? ""];
      if (!thread) throw new Error("not_found");
      if (typeof body["body"] === "string") {
        // A send (POST): the mock keeps no history, it just answers with the new message.
        return {
          id: `mock-${Date.now()}`,
          author: "You",
          authorRole: "member",
          at: new Date().toISOString(),
          body: body["body"],
          mine: true,
        };
      }
      return thread;
    }
    case "notifications":
      return list(notificationState);
    case "notification-update": {
      const targetId = String(body['id'] ?? "");
      notificationState = notificationState.map((item) =>
        item.id === targetId
          ? {
              ...item,
              read: body['read'] === undefined ? item.read : Boolean(body['read']),
              archived: body['archived'] === undefined ? item.archived : Boolean(body['archived']),
            }
          : item,
      );
      return notificationState.find((item) => item.id === targetId) ?? notificationState[0];
    }
    case "notification-read-all":
      notificationState = notificationState.map((item) => ({ ...item, read: true }));
      return list(notificationState);
    case "notification-preferences":
      if (body && Object.keys(body).length > 0) {
        prefsState = { ...prefsState, ...(body as Partial<NotificationPreferences>) };
      }
      return prefsState;
    case "calendar":
      return calendar;
    case "documents":
      return documents;
    case "data-room":
      return dataRoom;
    case "finance":
      return financeOverview;
    case "invoices":
      return list(invoices);
    case "payments":
      return list(payments);
    case "payouts":
      return list(payouts);
    case "refunds":
      return list(refunds);
    case "credits":
      return list(credits);
    case "history":
      return list(history);
    case "contracts":
      return list(contracts);
    case "contract": {
      const contract = contracts.find((item) => item.id === id);
      if (!contract) throw new Error("not_found");
      return contract;
    }
    case "trust":
      return trust;
    case "reviews":
      return list(reviewSubjects);
    case "review-submit":
      return { id: `rev-${String(body['subject'] ?? "")}`, submittedAt: "2026-09-06", status: "published" };
    case "support":
      return { ...support, tickets: ticketState };
    case "ticket-open": {
      ticketCounter += 1;
      const ticket: SupportTicket = {
        id: `TCK-${ticketCounter}`,
        subject: String(body['subject'] ?? "Support request"),
        category: String(body['category'] ?? "General"),
        status: "open",
        priority: (String(body['priority'] ?? "normal") as SupportTicket["priority"]),
        createdAt: "2026-09-06",
        updatedAt: "2026-09-06",
        resolution: "Waiting for a support agent to pick this up.",
        messages: [{ id: "t1", author: "You", at: "2026-09-06", body: String(body['body'] ?? "") }],
      };
      ticketState = [ticket, ...ticketState];
      return ticket;
    }
    case "profile-settings":
      if (body && Object.keys(body).length > 0) {
        profileState = { ...profileState, ...(body as Partial<ProfileSettings>) };
      }
      return profileState;
    case "privacy":
      if (body && Object.keys(body).length > 0) {
        privacyState = { ...privacyState, ...(body as Partial<PrivacySettings>) };
      }
      return privacyState;
    case "ai-memory":
      if (body && Object.keys(body).length > 0) {
        memoryState = { ...memoryState, ...(body as Partial<AIMemorySettings>) };
      }
      return memoryState;
    case "memory-forget": {
      const memId = String(body['id'] ?? "");
      memoryState = {
        ...memoryState,
        recentMemories: memoryState.recentMemories.filter((item) => item.id !== memId),
      };
      return memoryState;
    }
    case "system-status":
      return systemStatus;
    default:
      throw new Error("not_found");
  }
}
