// Shared by e2e/arabic-coverage.spec.ts: reads the visible interface text of <main> and scores it.
// Runs in the browser through page.evaluate, so it must not use anything from outside.
export function readVisibleText() {
  const root = document.querySelector("main") ?? document.body;
  const lines = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const el = node.parentElement;
    if (!el || el.closest("script,style,code,pre,kbd,bdi,svg,[data-user-content],[translate=no],.sr-only")) continue;
    const box = el.getBoundingClientRect();
    if (!box.width || !box.height || getComputedStyle(el).visibility === "hidden") continue;
    const text = node.textContent.replace(/\s+/g, " ").trim();
    if (text) lines.push(text);
  }
  return lines;
}

/** Names that stay in Latin letters in good Arabic copy. */
export const LATIN_NAMES =
  /\b(USAM|AI|API|UX|UI|SEO|CRM|MVP|QA|SaaS|PDF|CSV|NDA|SLA|KPI|VAT|SSO|SAML|SCIM|OIDC|MFA|EGP|USD|EUR|GBP|SAR|AED|InstaPay|Stripe|Visa|Mastercard|PayPal|WhatsApp|Google|GitHub|LinkedIn|Slack|Jira|Figma|React|Django|Python|Shopify|GDPR|UTC|Okta|Azure|Outlook|Zoom|Teams|Notion|Behance|Dribbble|Upwork|Fiverr|Dalel|English|Node\.js|Next\.js|dbt|Microsoft|Entra|HRIS|ATS|ERP|PCI|DSS|CVV|CVC|GMT)\b/g;
const NOT_COPY = /\S+@\S+|https?:\/\/\S+|\b[\w-]+\.(com|org|net|io|test)\b\S*|(?:\/[\w$.-]+)+|\b[A-Z]{2,}-?\d[\w-]*|\[[^\]]*\]|\b[\w]+[_][\w]+\b/g;

/** Share of Arabic letters among all letters, and the lines that still have English copy. */
export function score(lines, isUserContent = () => false) {
  let arabic = 0;
  let latin = 0;
  const english = [];
  for (const line of lines) {
    if (isUserContent(line) || /^[A-Z]{1,2}$/.test(line)) continue; // initials in an avatar
    const clean = line.replace(NOT_COPY, " ").replace(LATIN_NAMES, " ");
    const l = (clean.match(/[A-Za-z]/g) ?? []).length;
    arabic += (clean.match(/[\u0621-\u064a]/g) ?? []).length;
    latin += l;
    if (l > 1) english.push(line);
  }
  return { share: arabic + latin ? arabic / (arabic + latin) : 1, english };
}

const words = (text) => text.match(/[A-Za-z]{2,}/g) ?? [];

/**
 * The CI build shows demo data (src/services/mocks), and what a person typed stays in their own
 * language. A line is demo content when all its English words come from that data and the line is
 * not written anywhere in the interface code.
 * @param {string} demoSource text of the mock files
 * @param {string} interfaceSource text of every other source file, without the dictionaries
 */
export function demoContent(demoSource, interfaceSource) {
  const known = new Set(words(demoSource).map((word) => word.toLowerCase()));
  const inCode = (line) => interfaceSource.includes(`"${line}"`) || interfaceSource.includes(`>${line}<`);
  return (line) => {
    const english = words(line);
    return (
      english.length > 0 &&
      !inCode(line) &&
      english.every((word) => known.has(word.toLowerCase()))
    );
  };
}
