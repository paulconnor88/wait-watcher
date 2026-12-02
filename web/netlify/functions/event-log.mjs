// event-log: one function, forwarding every event to one Netlify Form, "event-log", so every event is exportable from
// the Netlify dashboard. Each event names its page; each page's events are checked against the list below, type by type
// and field by field. No identifiers: an event carrying a token, an email address, a postcode or a field it shouldn't
// have is refused. Emails never come here (the explorer's talk and feedback forms are their own).

const SLUG = /^[a-z0-9][a-z0-9-]{0,60}$/;
const ICB = /^[A-Z0-9]{2,8}$/;
const EMAIL = /[^\s@]+@[^\s@]+\.[^\s@]+/;
const POSTCODE = /\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b/i;
const TEXT = (max) => (v) => typeof v === "string" && v.trim().length > 0 && v.length <= max;
const ONE_OF = (...xs) => (v) => xs.includes(v);
const BOOL = (v) => typeof v === "boolean";
const TS = (v) => typeof v === "string" && !Number.isNaN(Date.parse(v));
const VIA = (v) => v === null || SLUG.test(v);

// The postcode lottery and the holding page: { type, page, area, via, arrival, ts } plus each type's own fields, as the
// prototype's event panel shows them. arrival: direct, post (via is a post's tag) or shared-link (via=share).
const AREA = (v) => v === "none" || SLUG.test(v);
const LOTTERY = {
  common: { page: ONE_OF("postcode-lottery", "home"), area: AREA, via: VIA, arrival: ONE_OF("direct", "post", "shared-link"), ts: TS },
  types: {
    "page-view": { "first?": (v) => v === true },
    "lookup": { result: ONE_OF("found", "not-recognised", "outside-england", "service-down") },
    "picker-open": {},
    "area-view": { how: ONE_OF("postcode", "picker", "compare", "post-link", "shared-link", "link"), "first?": (v) => v === true },
    "compare-add": { to: (v) => SLUG.test(v) },
    "compare-remove": { to: (v) => SLUG.test(v) },
    "compare-open": { to: (v) => SLUG.test(v) },
    "link-copied": {},
    "follow-click": { channel: ONE_OF("linkedin", "substack") },
  },
  pages: { home: ["page-view", "follow-click"] },
};

// The explorer, at /explore/ (deployed, unlinked)
const EXPLORE = {
  common: { page: ONE_OF("explore"), view: (v) => typeof v === "string" && /^\/explore\/(\?[A-Za-z0-9=&,%_.:-]{0,300})?$/.test(v),
            via: VIA, arrival: ONE_OF("post", "direct"), ts: TS },
  types: {
    "view-ping": {},
    "control-change": { control: ONE_OF("sp", "by", "measure", "month"), value: (v) => typeof v === "string" && /^[a-z0-9:-]{1,60}$/.test(v) },
    "highlight": { area: (v) => ICB.test(v), on: BOOL },
    "view-switch": { to: ONE_OF("rank", "compare", "trend") },
    "show-all": { on: BOOL },
    "picker-open": { picker: ONE_OF("measure", "sp", "by", "month", "area") },
    "miss": { question: TEXT(300), picker: ONE_OF("measure", "sp", "by", "month", "area") },
    "take-away": { action: ONE_OF("download-png", "copy-sentence", "copy-link") },
    "pulse": { expected: ONE_OF("yes", "unsure", "off"), "comment?": TEXT(1000) },
    "purpose": { purpose: ONE_OF("news", "nhs", "own-care", "research", "curious") },
    "post-chart": { post: (v) => SLUG.test(v), chart: (v) => Number.isInteger(v) && v >= 1 && v <= 50 },
    "post-click": { post: (v) => SLUG.test(v), from: ONE_OF("banner", "appears-in", "written-about", "latest-writing") },
    "talk-declined": {},
    "substack-click": {},
  },
};
// The monthly release pages, /releases/<yyyy-mm>/: page views, measure switches, postcode box uses (the result only,
// never the postcode) and Copy clicks, nothing else.
const RELEASE = {
  common: { page: ONE_OF("release"), area: (v) => v === "none", release: (v) => typeof v === "string" && /^\d{4}-\d{2}$/.test(v),
            via: VIA, arrival: ONE_OF("direct", "post", "shared-link"), ts: TS },
  types: {
    "page-view": { "first?": (v) => v === true },
    "switch": { control: ONE_OF("moved"), value: (v) => typeof v === "string" && /^[a-z0-9_]{1,40}$/.test(v) },
    "lookup": { result: ONE_OF("found", "not-recognised", "outside-england", "service-down") },
    "copy": { action: ONE_OF("sentences", "link") },
    "follow-click": { channel: ONE_OF("linkedin", "substack") },
  },
};
// The monthly report, /monthly-release/ (web/monthly_release_page.py): page views, the areas chart's measure tabs, which
// notes ("About this chart" and the like) get opened, follow clicks, and Copy link / Download PDF. Nothing typed, nothing about the reader.
const MONTHLY = {
  common: { page: ONE_OF("monthly-release"), area: (v) => v === "none", release: (v) => typeof v === "string" && /^\d{4}-\d{2}$/.test(v),
            via: VIA, arrival: ONE_OF("direct", "post", "shared-link"), ts: TS },
  types: {
    "page-view": { "first?": (v) => v === true },
    "switch": { control: ONE_OF("area-measure"), value: ONE_OF("waits", "over_52", "pct_under_18", "tests_pct_over_6") },
    "notes-open": { section: (v) => SLUG.test(v) },
    "follow-click": { channel: ONE_OF("linkedin", "substack") },
    // Copy link and Download PDF, from the bar that docks at the bottom or the row at the end of the report; a chart's
    // own Copy link (which chart, by its anchor) and the summary's
    "copy": { action: ONE_OF("link", "chart-link", "summary-link"), from: ONE_OF("bar", "end", "chart", "summary"),
              "chart?": (v) => SLUG.test(v) },
    "download": { action: ONE_OF("pdf"), from: ONE_OF("bar", "end") },
  },
};
// The scan waits page, /scan-waits/ (web/scan_pages.py, version 4; unlinked). Counts only: page views, the
// search card coming into view (once per visit), the scan chosen, the lookup's result (never the
// postcode, the place, the trust searched for or the providers shown), how many rows were listed, "show more", the
// "not sure which scan" panel, the summary copied, the notes opened, the optional "what best describes you" answer (sent
// with the lookup, or when it is changed), the two feedback answers, "tell us more", a tap on "Yes, that's it" when
// the page's COUNT_TRUST_CONFIRM switch is on (never which trust), and
// the private follow-up (shown, link tapped) when it is switched on.
const SCANS = ONE_OF("mri", "ct", "ultrasound");
const STAGES = ONE_OF("waiting", "not-referred", "someone-else", "interested", "none");
const SCAN = {
  common: { page: ONE_OF("scan-waits"), area: (v) => v === "none", via: VIA, arrival: ONE_OF("direct", "post", "shared-link"), ts: TS },
  types: {
    "page-view": { "first?": (v) => v === true },
    "search-seen": {},
    "choice": { control: ONE_OF("scan", "stage"), value: ONE_OF("mri", "ct", "ultrasound", "waiting", "not-referred", "someone-else", "interested") },
    "lookup": { result: ONE_OF("found", "not-recognised", "outside-england", "no-fair-figure", "service-down"), scan: SCANS,
                how: ONE_OF("postcode", "trust"), stage: STAGES },
    "results": { count: (v) => Number.isInteger(v) && v >= 0 && v <= 30, scan: SCANS },
    "show-more": { scan: SCANS },
    "scan-help": {},
    "summary-copied": { scan: SCANS },
    "notes-open": {},
    "feedback": { useful: ONE_OF("yes", "no", "none"),
                  private: ONE_OF("yes", "maybe", "no", "cannot-afford", "none") },
    "trust-confirmed": { scan: SCANS },
    "tell-us-more": {},
    "private-shown": {},
    "private-link": {},
    "follow-click": { channel: ONE_OF("linkedin", "substack") },
  },
};
const FAMILY = { "scan-waits": SCAN, "postcode-lottery": LOTTERY, home: LOTTERY, explore: EXPLORE, release: RELEASE, "monthly-release": MONTHLY };

// The form's fields: everything any event can carry. web/tool_pages.py's static copy of the form must list exactly
// these (the build checks), so Netlify stores every one.
export const FIELDS = ["type", "page", "view", "area", "via", "arrival", "ts", "first", "result", "how", "to", "channel", "control", "value",
  "on", "picker", "question", "action", "expected", "comment", "purpose", "post", "chart", "from", "release", "section", "scan", "stage", "count", "useful", "private"];

export function validate(ev) {
  if (!ev || typeof ev !== "object" || Array.isArray(ev)) return "not an object";
  const fam = FAMILY[ev.page];
  if (!fam) return "unknown page";
  const own = fam.types[ev.type];
  if (!own || (fam.pages && fam.pages[ev.page] && !fam.pages[ev.page].includes(ev.type))) return `unknown type for ${ev.page}`;
  const allowed = new Set(["type", ...Object.keys(fam.common), ...Object.keys(own).map((k) => k.replace("?", ""))]);
  const extra = Object.keys(ev).filter((k) => !allowed.has(k));
  if (extra.length) return `fields not allowed on ${ev.type}: ${extra.join(", ")}`;
  for (const [k, ok] of Object.entries(fam.common)) if (!ok(ev[k] ?? null)) return `bad ${k}`;
  for (const [key, ok] of Object.entries(own)) {
    const k = key.replace("?", ""), optional = key.endsWith("?");
    if (ev[k] == null) { if (!optional) return `missing ${k}`; continue; }
    if (!ok(ev[k])) return `bad ${k}`;
  }
  const strings = Object.values(ev).filter((v) => typeof v === "string").map(safeDecode);
  if (strings.some((v) => EMAIL.test(v))) return "contains an email address";
  if (strings.some((v) => POSTCODE.test(v))) return "contains a postcode";
  return null;
}
const safeDecode = (s) => { try { return decodeURIComponent(s); } catch { return s; } };

export default async (req) => {
  if (req.method !== "POST") return new Response("POST only", { status: 405, headers: { Allow: "POST" } });
  const raw = await req.text();
  if (raw.length > 4000) return new Response("too large", { status: 413 });
  let ev;
  try { ev = JSON.parse(raw); } catch { return new Response("not JSON", { status: 400 }); }
  const problem = validate(ev);
  if (problem) return new Response(problem, { status: 422 });
  // The deploy that called us (a draft's own URL, or the live domain), so the form is the one that deploy detected
  const site = new URL(req.url).origin || process.env.URL;
  const body = new URLSearchParams({ "form-name": "event-log", "bot-field": "" });
  for (const k of FIELDS) body.set(k, ev[k] == null ? "" : String(ev[k]));
  const r = await fetch(`${site}/`, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body });
  return new Response(r.ok ? "ok" : "form refused", { status: r.ok ? 202 : 502 });
};
