/** English source text for the Junior Launchpad. Arabic is in src/i18n/phrases.ts. */

export const STAGE_LABEL: Record<string, string> = {
  profile: "Finish your profile",
  first_proposal: "Send your first proposal",
  first_project: "Win and deliver your first project",
  established: "You have delivered work on USAM",
};

export const STEP_LABEL: Record<string, string> = {
  photo: "Add a profile photo",
  headline: "Write a headline",
  skills: "Add at least 3 skills",
  skill_evidence: "Add evidence to one of your skills",
  portfolio: "Add a portfolio item",
  rates: "Set your rate",
  availability: "Set your weekly hours",
  verification: "Verify your identity",
};

export const PROGRESSION_LABEL: Record<string, string> = {
  first_proposal: "Send your first proposal",
  first_win: "Have a proposal accepted",
  first_delivery: "Deliver a project",
  first_review: "Receive a client review",
};

export const TEMPLATE_TEXT: Record<string, { title: string; body: string }> = {
  landing_page: {
    title: "Landing page",
    body: "One page that explains an offer and asks for one action.",
  },
  logo_basic: {
    title: "Logo and basic identity",
    body: "A logo, two colours and a font choice for a small brand.",
  },
  translation_ar_en: {
    title: "Arabic and English translation",
    body: "Translate a short document between Arabic and English.",
  },
  social_posts: {
    title: "Social media posts",
    body: "A set of posts for one channel, written to a brief.",
  },
  data_entry: {
    title: "Data entry and clean-up",
    body: "Move records into a clean sheet and fix obvious errors.",
  },
};
