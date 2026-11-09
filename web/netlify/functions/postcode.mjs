// postcode: the postcode lottery's lookup. The page POSTs a postcode here (in the body, so it's never in a URL or a
// request log); this asks postcodes.io (ONS Postcode Directory, Open Government Licence) for its NHS area and sends
// back only that area's ONS code. Nothing is stored or logged: there is no console output here, by design.
// Answers: { result: "found", ons } | { result: "not-recognised" } | { result: "outside-england" } | { result: "service-down" }

const FULL = /^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$/;          // a whole UK postcode, spaces removed
const TIMEOUT_MS = 3500;
const answer = (result, extra = {}) =>
  new Response(JSON.stringify({ result, ...extra }), { status: 200, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });

export async function lookup(raw, fetchImpl = fetch) {
  const pc = String(raw || "").toUpperCase().replace(/\s+/g, "");
  if (!FULL.test(pc)) return { result: "not-recognised" };
  if (/^(GY|JE|IM)/.test(pc)) return { result: "outside-england" };   // the Channel Islands and the Isle of Man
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
  if (res.country && res.country !== "England") return { result: "outside-england" };
  const ons = res.codes && res.codes.icb;
  return /^E54\d{6}$/.test(ons || "") ? { result: "found", ons } : { result: "service-down" };
}

export default async (req) => {
  if (req.method !== "POST") return new Response("POST only", { status: 405, headers: { Allow: "POST" } });
  const raw = await req.text();
  if (raw.length > 200) return answer("not-recognised");
  let pc;
  try { pc = JSON.parse(raw).postcode; } catch { return answer("not-recognised"); }
  const { result, ons } = await lookup(pc);
  return answer(result, ons ? { ons } : {});
};
