/** Types for cross-platform surfaces shared by every workspace and role. */

/* ---------------------------------- chat ---------------------------------- */

/** Card data of a custom offer message (Spec 08). Amounts are strings from the server. */
export type OfferPayload = {
  status: "open" | "accepted" | "declined";
  title: string;
  scope: string;
  milestones: { name: string; amount: string; days: number }[];
  total: string;
  currency: string;
  deliveryDays: number;
  revisions: number;
  contractId?: string;
};

export type ConversationKind = "client" | "provider" | "team" | "support" | "system";

export type Conversation = {
  id: string;
  title: string;
  kind: ConversationKind;
  participants: { id: string; name: string; role: string }[];
  project?: string | undefined;
  lastMessage: string;
  lastAt: string;
  unread: number;
  archived: boolean;
  mentions: number;
  attachments: number;
};

export type ChatMessage = {
  id: string;
  author: string;
  authorRole: string;
  at: string;
  body: string;
  mine: boolean;
  mention?: boolean | undefined;
  voice?: { duration: string; transcript: string } | undefined;
  attachments?: { id: string; name: string; size: string }[] | undefined;
  /* Spec 07. Only the real API sends these; older rows and the mock adapter omit them. */
  seq?: number | undefined;
  kind?: "text" | "offer" | "system" | "file" | undefined;
  senderId?: string | null | undefined;
  replyTo?: string | null | undefined;
  editedAt?: string | null | undefined;
  deleted?: boolean | undefined;
  read?: boolean | undefined;
  payload?: { files?: ChatFile[]; masked?: string[]; offer?: OfferPayload } | undefined;
  /** Set on the answer to a send when contact details were hidden. */
  maskedNotice?: "contact_masked" | undefined;
  /** Client only: shown while the send is in flight. */
  pending?: boolean | undefined;
};

export type ChatFile = { id: string; name: string; size: number; mime: string; scanStatus: string };

export type MissedEvents = {
  messages: ChatMessage[];
  updated: ChatMessage[];
  lastSeq: number;
  hasMore: boolean;
  serverTime: string;
};

export type UnreadCounts = { messages: number; notifications: number };

export type ConversationThread = {
  conversation: Conversation;
  messages: ChatMessage[];
  aiSummary: { headline: string; points: string[]; decisions: string[]; openQuestions: string[] };
  suggestedReplies: { id: string; tone: string; body: string }[];
  meetingSlots: { id: string; label: string; at: string }[];
  page?: { hasMore: boolean; nextBefore: number | null } | undefined;
};

/* ------------------------------ notifications ------------------------------ */

export type NotificationCategory =
  | "messages"
  | "projects"
  | "payments"
  | "approvals"
  | "opportunities"
  | "matches"
  | "contracts"
  | "security"
  | "system"
  | "ai";

export type PlatformNotification = {
  id: string;
  category: NotificationCategory;
  title: string;
  body: string;
  at: string;
  read: boolean;
  archived: boolean;
  important: boolean;
};

export type NotificationChannelPrefs = {
  category: NotificationCategory;
  email: boolean;
  push: boolean;
  inApp: boolean;
  sms: boolean;
};

export type NotificationPreferences = {
  channels: NotificationChannelPrefs[];
  digest: "off" | "daily" | "weekly";
  quietHours: { enabled: boolean; from: string; to: string; timezone: string };
  /** International format (+20…). Used only for WhatsApp messages. Absent from the mock. */
  whatsappNumber?: string;
};

/* --------------------------------- calendar -------------------------------- */

export type CalendarEventKind = "meeting" | "deadline" | "milestone" | "booking" | "availability" | "event";

export type CalendarEvent = {
  id: string;
  title: string;
  kind: CalendarEventKind;
  date: string;
  start: string;
  end: string;
  project?: string | undefined;
  attendees: string[];
  location: string;
  note: string;
};

export type CalendarData = {
  month: string;
  today: string;
  events: CalendarEvent[];
  availability: { day: string; hours: string; status: "open" | "limited" | "blocked" }[];
  bookings: { id: string; title: string; with: string; at: string; status: string }[];
};

/* -------------------------------- documents -------------------------------- */

export type DocumentFile = {
  id: string;
  name: string;
  folder: string;
  type: string;
  size: string;
  tags: string[];
  owner: string;
  updatedAt: string;
  versions: { id: string; label: string; at: string; author: string; note: string }[];
  permissions: { role: string; access: "view" | "comment" | "edit" | "owner" }[];
  activity: { id: string; at: string; actor: string; action: string }[];
  restricted: boolean;
  previewText: string;
};

export type DocumentsData = {
  folders: { id: string; name: string; count: number }[];
  tags: string[];
  files: DocumentFile[];
};

export type DataRoom = {
  id: string;
  project: string;
  status: "active" | "expiring" | "closed";
  expiresAt: string;
  downloadControl: "blocked" | "watermarked" | "allowed";
  files: { id: string; name: string; classification: string; size: string }[];
  roles: { role: string; access: string; members: number }[];
  accessLog: { id: string; at: string; actor: string; action: string; file: string }[];
};

/* --------------------------------- finance --------------------------------- */

export type FinanceOverview = {
  balance: string;
  pending: string;
  paid: string;
  fees: string;
  credits: string;
  nextPayout: string;
  currency: string;
  breakdown: { label: string; value: string; hint: string }[];
};

export type FinanceRow = {
  id: string;
  reference: string;
  counterparty: string;
  description: string;
  amount: string;
  status: string;
  date: string;
  method?: string | undefined;
};

/* -------------------------------- contracts -------------------------------- */

export type ContractStatus =
  | "draft"
  | "review"
  | "sent"
  | "signed"
  | "active"
  | "completed"
  | "cancelled"
  | "expired";

export type PlatformContract = {
  id: string;
  title: string;
  counterparty: string;
  status: ContractStatus;
  type: string;
  value: string;
  startsAt: string;
  endsAt: string;
  updatedAt: string;
  scope: string[];
  milestones: { id: string; name: string; amount: string; due: string; status: string }[];
  terms: { label: string; value: string }[];
  signatures: { party: string; name: string; status: string; at: string }[];
  documents: { id: string; name: string; at: string }[];
};

/* ---------------------------------- trust ---------------------------------- */

export type VerificationTrack = {
  id: string;
  name: string;
  description: string;
  status: "verified" | "in_review" | "action_required" | "not_started";
  completedAt?: string | undefined;
  requirements: { label: string; done: boolean }[];
};

export type TrustProfile = {
  score: number;
  tier: string;
  explanation: string;
  factors: { label: string; value: string; weight: string }[];
  tracks: VerificationTrack[];
  /** Spec 09. Absent in demo data. */
  dss?: { visible: boolean; score: number | null; label: string | null; sampleSize: number };
  badges?: { kind: string; skill: string | null; awardedAt: string }[];
};

/* --------------------------------- reviews --------------------------------- */

export type ReviewSubject = {
  id: string;
  project: string;
  counterparty: string;
  role: string;
  completedAt: string;
  outcome: string;
};

export type ReviewCriteria = "quality" | "communication" | "timeliness" | "value" | "would_rehire";

/* --------------------------------- support --------------------------------- */

export type SupportArticle = { id: string; title: string; category: string; excerpt: string; body: string };

export type SupportTicket = {
  id: string;
  subject: string;
  category: string;
  status: "open" | "in_progress" | "waiting" | "resolved" | "escalated";
  priority: "low" | "normal" | "high" | "urgent";
  createdAt: string;
  updatedAt: string;
  resolution: string;
  messages: { id: string; author: string; at: string; body: string }[];
};

export type SupportData = {
  articles: SupportArticle[];
  faqs: { id: string; question: string; answer: string }[];
  tickets: SupportTicket[];
};

/* --------------------------------- settings -------------------------------- */

export type ProfileSettings = {
  fullName: string;
  headline: string;
  bio: string;
  avatarUrl: string;
  skills: string[];
  languages: { name: string; level: string }[];
  location: string;
  timezone: string;
  pronouns: string;
};

export type PrivacySettings = {
  profileVisibility: "public" | "clients_only" | "private";
  searchIndexing: boolean;
  showEarnings: boolean;
  dataPermissions: { id: string; label: string; description: string; enabled: boolean }[];
  portfolioPermissions: { id: string; label: string; description: string; enabled: boolean }[];
};

export type AIMemorySettings = {
  enabled: boolean;
  scopes: {
    id: string;
    label: string;
    description: string;
    enabled: boolean;
    retention: string;
    items: number;
  }[];
  access: { id: string; label: string; description: string; enabled: boolean }[];
  recentMemories: { id: string; scope: string; summary: string; at: string }[];
};

/* ---------------------------------- status --------------------------------- */

/** "unknown": the platform has no recent evidence either way. It is never shown as working. */
export type ServiceState = "operational" | "degraded" | "down" | "unknown";

export type SystemStatus = {
  overall: ServiceState;
  updatedAt: string;
  services: { id: string; name: string; state: ServiceState; checkedAt: string }[];
  incidents: {
    id: string;
    title: string;
    state: string;
    startedAt: string;
    impact: string;
    updates: { at: string; body: string }[];
  }[];
  maintenance: { id: string; title: string; window: string; impact: string }[];
};
