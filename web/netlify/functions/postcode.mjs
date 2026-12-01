// postcode: the postcode lottery's lookup. The page POSTs a postcode here (in the body, so it's never in a URL or a
// request log); this asks postcodes.io (ONS Postcode Directory, Open Government Licence) for its NHS area and sends
// back only that area's ONS code. Nothing is stored or logged: there is no console output here, by design.
// Answers: { result: "found", ons } | { result: "not-recognised" } | { result: "outside-england" } | { result: "service-down" }
// /scan-waits/ asks with { postcode, near: true } and also gets, for listing nearby providers in the visitor's own
// browser: sub (the NHS sub-area's code, e.g. "15F") and lat and lon rounded to two decimal places (about half a mile:
// a neighbourhood, not an address). For a postcode outside England it also gets country ("Scotland", "Wales",
// "Northern Ireland", "Channel Islands" or "Isle of Man"), so the page can say where it is. Still nothing stored or logged.

const FULL = /^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$/;          // a whole UK postcode, spaces removed
const TIMEOUT_MS = 3500;
const COUNTRIES = ["Scotland", "Wales", "Northern Ireland", "Channel Islands", "Isle of Man"];
const answer = (result, extra = {}) =>
  new Response(JSON.stringify({ result, ...extra }), { status: 200, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });

export async function lookup(raw, fetchImpl = fetch, near = false) {
  const pc = String(raw || "").toUpperCase().replace(/\s+/g, "");
  if (!FULL.test(pc)) return { result: "not-recognised" };
  if (/^(GY|JE|IM)/.test(pc))   // the Channel Islands and the Isle of Man
    return { result: "outside-england", ...(near ? { country: pc.startsWith("IM") ? "Isle of Man" : "Channel Islands" } : {}) };
  let r;
  try {
    r = await fetchImpl(`https://api.postcodes.io/postcodes/${encodeURIComponent(pc)}`, { signal: AbortSignal.timeout(TIMEOUT_MS), headers: { "User-Agent": "the-waiting-times" } });
  } catch {
    return { result: "service-down" };
  }
  if (r.status === 404) return { result: "not-recognised" };
  if (!r.ok) return { result: "service-down" };
  let body;
  try { body = await r.json(); } catch { return { result: "service-down" }; }
  const res = body && body.result;
  if (!res) return { result: "not-recognised" };
  if (res.country && res.country !== "England")
    return { result: "outside-england", ...(near && COUNTRIES.includes(res.country) ? { country: res.country } : {}) };
  const ons = res.codes && res.codes.icb;
  if (!/^E54\d{6}$/.test(ons || "")) return { result: "service-down" };
  if (!near) return { result: "found", ons };
  const sub = res.codes.ccg_id, round2 = (v) => Math.round(v * 100) / 100;
  if (!/^[A-Z0-9]{3,5}$/.test(sub || "") || typeof res.latitude !== "number" || typeof res.longitude !== "number") return { result: "service-down" };
  return { result: "found", ons, sub, lat: round2(res.latitude), lon: round2(res.longitude) };
}

export default async (req) => {
  if (req.method !== "POST") return new Response("POST only", { status: 405, headers: { Allow: "POST" } });
  const raw = await req.text();
  if (raw.length > 200) return answer("not-recognised");
  let pc, near;
  try { const q = JSON.parse(raw); pc = q.postcode; near = q.near === true; } catch { return answer("not-recognised"); }
  const { result, ...rest } = await lookup(pc, fetch, near);
  return answer(result, rest);
};
