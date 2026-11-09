// The data tool's core, shared by every /data/ page: the index, the Query object and its one resolver, the question
// parser, events (Netlify Forms and the event-log function), the gate and saved views. No framework, no build step.
// Every figure a page shows comes from a cut file in /data/cuts/; nothing here computes or rounds a figure.
(function (root) {
  "use strict";

  // ---------------------------------------------------------------- config
  // The gate's trigger. "explore-and-save": on Save, or when the visitor runs their own new cut beyond the first.
  // "save-only": on Save only. Switch if gate abandonment (gate-ping, outcome=abandoned) is ugly.
  const GATE_TRIGGER = "explore-and-save";
  const PULSE_MIN = 20;              // no pulse score until this many responses for a view
  const EVENT_URL = "/.netlify/functions/event-log";

  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = {
    get(k, s) { try { return JSON.parse((s ? sessionStorage : localStorage).getItem(k)); } catch (e) { return null; } },
    set(k, v, s) { try { (s ? sessionStorage : localStorage).setItem(k, JSON.stringify(v)); } catch (e) {} },
  };

  // ---------------------------------------------------------------- formatting (display only: values come from the cut)
  const fmt = {
    n: (v) => Number(v).toLocaleString("en-GB"),
    pct: (v) => (v >= 0.05 ? Number(v).toFixed(1) : String(v)) + "%",
    weeks: (v) => Number(v).toFixed(1) + " weeks",
    oneIn: (row) => (row.over52wPct >= 50 ? fmt.pct(row.over52wPct) : `about 1 in ${fmt.n(row.oneIn)}`),
    ordinal: (n) => n + (n % 100 >= 11 && n % 100 <= 13 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th")),
  };
  const monthLabel = (m) => new Date(`${m}-01T12:00:00Z`).toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });
  const monthShort = (m) => new Date(`${m}-01T12:00:00Z`).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });

  // ---------------------------------------------------------------- data files
  const cache = {};
  const getJSON = (url) => (cache[url] ||= fetch(url).then((r) => { if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.json(); }));
  const loadIndex = () => getJSON("/data/v1/index.json").then(prepareIndex);   // /data/index.json is the explorer's
  const loadCut = (sp, month) => getJSON(`/data/cuts/${encodeURIComponent(sp)}/${encodeURIComponent(month)}.json`);
  const loadPosts = () => getJSON("/data/posts.json").catch(() => ({ posts: [] }));
  const loadPulse = () => getJSON("/data/pulse.json").catch(() => ({ counts: {} }));

  let prepared = null;
  function prepareIndex(ix) {
    if (prepared && prepared.raw === ix) return prepared.ix;
    ix.sp = Object.fromEntries(ix.specialties.map((s) => [s.slug, s]));
    ix.measure = Object.fromEntries(ix.measures.map((m) => [m.id, m]));
    ix.grouping = Object.fromEntries(ix.groupings.map((g) => [g.id, g]));
    ix.area = { icb: Object.fromEntries(ix.areas.icb.map((a) => [a.id, a])), trust: Object.fromEntries(ix.areas.trust.map((a) => [a.id, a])) };
    prepared = { raw: ix, ix };
    return ix;
  }

  // ---------------------------------------------------------------- the Query object and its one resolver
  // A Query is four slots: { sp, measure, area: { type: "england" | "icb" | "trust", id }, month }. Typed search, explore
  // and the builder all make one, and toUrl() is the only way any of them becomes a view URL (acceptance criterion 5).
  function normalise(ix, q) {
    const sp = ix.sp[q.sp];
    return {
      sp: q.sp || null,
      measure: q.measure || null,
      area: q.area && q.area.type && q.area.type !== "england" ? { type: q.area.type, id: q.area.id } : q.area ? { type: "england" } : null,
      month: q.month || (sp ? sp.months[sp.months.length - 1] : null),
    };
  }

  // Problems that stop a Query running, by slot. Sync: from the index only. resolveWithCut() adds the cut's own checks.
  function problems(ix, q) {
    const out = {};
    const sp = ix.sp[q.sp];
    if (!q.sp) out.sp = "Choose a treatment.";
    else if (!sp) out.sp = "There is no checked cut for that treatment.";
    if (!q.measure) out.measure = "Choose what to measure.";
    else if (!ix.measure[q.measure]) out.measure = "That measure isn't in the checked cuts.";
    if (!q.area) out.area = "Choose where: all of England, an NHS area or a trust.";
    else if (q.area.type !== "england" && !(ix.area[q.area.type] || {})[q.area.id]) out.area = "That organisation isn't in the latest data.";
    if (q.measure === "trend" && q.area && q.area.type === "trust") out.area = "Change over time covers England and NHS areas. There are no trust series in the checked cuts.";
    if (sp && q.month && !sp.months.includes(q.month)) out.month = `No cut for ${monthLabel(q.month)}. Months that exist: ${monthLabel(sp.months[0])} to ${monthLabel(sp.months[sp.months.length - 1])}.`;
    if (q.measure === "trend" && sp && q.month === sp.months[0]) out.month = `A change needs two months: choose a month after ${monthLabel(sp.months[0])}.`;
    return out;
  }

  async function resolveWithCut(ix, q) {
    const p = problems(ix, q);
    if (Object.keys(p).length) return { ok: false, problems: p };
    if (q.area.type !== "england") {
      const cut = await loadCut(q.sp, q.month);
      const rows = q.area.type === "trust" ? cut.byTrust : cut.byIcb;
      if (!rows.some((r) => r.id === q.area.id)) {
        p.area = `${areaName(ix, q.area)} has no ${ix.sp[q.sp].name.toLowerCase()} waits in ${cut.monthLabel}.`;
        return { ok: false, problems: p };
      }
    }
    return { ok: true, problems: {}, url: toUrl(q) };
  }

  function toUrl(q, extra = {}) {
    const by = extra.by || (q.area && q.area.type === "trust" ? "trust" : "icb");
    let u = `/data/view/?sp=${encodeURIComponent(q.sp)}&by=${by}&measure=${q.measure}&month=${q.month}`;
    if (q.area && q.area.type !== "england") u += `&area=${encodeURIComponent(q.area.id)}`;
    if (extra.chart) u += `&chart=${extra.chart}`;
    if (extra.via) u += `&via=${encodeURIComponent(extra.via)}`;
    return u;
  }

  const cutKey = (q) => `${q.sp}|${q.month}`;   // the gate's unit: one cut file (every tab and filter of it stays free)
  const areaName = (ix, a) => (!a || a.type === "england" ? "England" : ((ix.area[a.type] || {})[a.id] || {}).name || a.id);
  const spPhrase = (ix, slug) => {
    const s = ix.sp[slug], name = s.name.toLowerCase().replace(/,/g, "");
    return ix.grammar.ambiguousSpecialty[name] ? s.synonyms[0] : s.name.toLowerCase();
  };

  // The plain-English question for a Query (the builder's live sentence; it parses back to the same Query).
  function describe(ix, q) {
    const sp = q.sp && ix.sp[q.sp] ? spPhrase(ix, q.sp) : "[treatment]";
    const where = !q.area ? "[where]" : q.area.type === "england" ? "in England" : `${q.area.type === "trust" ? "at" : "in"} ${areaName(ix, q.area)}`;
    const when = q.month ? monthLabel(q.month) : "[month]";
    if (q.measure === "median") return `How long are ${sp} waits ${where}, in ${when}?`;
    if (q.measure === "over52w") return `How many ${sp} waits had passed a year ${where}, in ${when}?`;
    if (q.measure === "trend") return `How has the share of ${sp} waits over a year changed ${where} since ${ix.trendFromLabel}, to ${when}?`;
    return `[What to measure] for ${sp} waits ${where}, in ${when}?`;
  }

  // ---------------------------------------------------------------- the question parser (constrained grammar, no AI)
  const norm = (t) => String(t).toLowerCase().replace(/[’‘]/g, "'").replace(/&/g, " and ").replace(/'/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  const words = (t) => (t ? norm(t).split(" ") : []);

  let lexicon = null;
  function lex(ix) {
    if (lexicon && lexicon.ix === ix) return lexicon;
    const phrases = [];
    const add = (text, kind, value) => { const w = words(text); if (w.length) phrases.push({ w, kind, value }); };
    ix.specialties.forEach((s) => { add(s.name, "sp", s.slug); s.synonyms.forEach((x) => add(x, "sp", s.slug)); });
    Object.entries(ix.grammar.ambiguousSpecialty).forEach(([t, slugs]) => add(t, "spAmb", slugs.filter((x) => ix.sp[x])));
    ix.measures.forEach((m) => m.synonyms.forEach((x) => add(x, "measure", m.id)));
    ix.grammar.england.forEach((x) => add(x, "england", true));
    const stop = new Set(ix.grammar.areaStopwords.map(norm));
    const tokenMap = {};
    for (const type of ["icb", "trust"]) {
      for (const a of ix.areas[type]) {
        const ref = { type, id: a.id };
        const names = [a.name, a.full].filter(Boolean);
        if (type === "icb") names.push(`NHS ${a.name}`);
        if (type === "trust") {
          const core = a.name.replace(/ NHS( Foundation)? Trust$/, "");
          names.push(core, core.replace(/^The /, ""));
        }
        new Set(names.map(norm)).forEach((n) => add(n, "area", ref));
        words(a.name).forEach((t) => { if (t.length >= 3 && !stop.has(t) && !/^\d+$/.test(t)) (tokenMap[t] ||= []).push(ref); });
      }
    }
    phrases.sort((a, b) => b.w.length - a.w.length);
    lexicon = { ix, phrases, tokenMap, months: ix.grammar.monthNames, broad: new Set(ix.grammar.areaBroad.map(norm)) };
    return lexicon;
  }

  // Returns { status: "full" | "partial" | "none" | "personal", q, slots, text }. Each slot is one of
  // { state: "ok", value, from, defaulted? } | { state: "ambiguous", candidates, term, note? } | { state: "missing", note? }.
  function parse(ix, text) {
    const L = lex(ix);
    const personal = ix.grammar.personal.some((re) => new RegExp(re, "i").test(text));
    // "2026-08" and "08/2026" read as month names, so one month reader handles every form
    let t = String(text).replace(/\b(20\d\d)-(0[1-9]|1[0-2])\b/g, (_, y, m) => `${monthLabel(`${y}-${m}`)}`);
    const tok = words(t), used = tok.map(() => false), hits = [];
    for (const p of L.phrases) {
      for (let i = 0; i + p.w.length <= tok.length; i++) {
        if (p.w.every((w, k) => tok[i + k] === w && !used[i + k])) {
          for (let k = 0; k < p.w.length; k++) used[i + k] = true;
          hits.push({ ...p, at: i, text: tok.slice(i, i + p.w.length).join(" ") });
        }
      }
    }
    const of = (kind) => hits.filter((h) => h.kind === kind);
    const slots = {};

    // Treatment
    const spSlugs = [...new Set(of("sp").map((h) => h.value))];
    const spAmb = of("spAmb");
    if (spSlugs.length === 1) slots.sp = { state: "ok", value: spSlugs[0], from: of("sp")[0].text };
    else if (spSlugs.length > 1) slots.sp = { state: "ambiguous", candidates: spSlugs, term: of("sp").map((h) => h.text).join(" and ") };
    else if (spAmb.length) slots.sp = { state: "ambiguous", candidates: [...new Set(spAmb.flatMap((h) => h.value))], term: spAmb[0].text };
    else slots.sp = { state: "missing" };

    // Measure: change over time is a series of waits over a year, so "over a year" + "changed" is the trend
    const ms = new Set(of("measure").map((h) => h.value));
    const mFrom = of("measure").map((h) => h.text).join(", ");
    if (ms.has("trend") && ms.has("median")) slots.measure = { state: "ambiguous", candidates: ["trend", "median"], term: mFrom, note: "Change over time covers waits over a year only. Which do you want?" };
    else if (ms.has("trend")) slots.measure = { state: "ok", value: "trend", from: mFrom };
    else if (ms.size === 2) slots.measure = { state: "ambiguous", candidates: ["median", "over52w"], term: mFrom };
    else if (ms.size === 1) slots.measure = { state: "ok", value: [...ms][0], from: mFrom };
    else slots.measure = { state: "missing" };

    // Area
    const areaHits = of("area"), eng = of("england");
    const uniq = (refs) => [...new Map(refs.map((r) => [`${r.type}:${r.id}`, r])).values()];
    if (areaHits.length) {
      const refs = uniq(areaHits.map((h) => h.value));
      slots.area = refs.length === 1 ? { state: "ok", value: refs[0], from: areaHits[0].text } : { state: "ambiguous", candidates: refs, term: areaHits.map((h) => h.text).join(" and ") };
    } else {
      // A place word that is part of more than one name, or of one name typed in part, is always a question, never a guess
      const loose = tok.filter((w, i) => !used[i] && L.tokenMap[w]);
      const broad = tok.filter((w, i) => !used[i] && L.broad.has(w));
      if (loose.length) {
        const sets = loose.map((w) => L.tokenMap[w].map((r) => `${r.type}:${r.id}`));
        let keys = sets.reduce((a, b) => a.filter((x) => b.includes(x)));
        if (!keys.length) keys = [...new Set(sets.flat())];
        const all = uniq(loose.flatMap((w) => L.tokenMap[w]));
        slots.area = { state: "ambiguous", candidates: all.filter((r) => keys.includes(`${r.type}:${r.id}`)), term: loose.join(" ") };
        for (let i = 0; i < tok.length; i++) if (loose.includes(tok[i])) used[i] = true;
      } else if (broad.length) {
        const cands = [...ix.areas.icb, ...ix.areas.trust].filter((a) => words(a.name).some((w) => broad.includes(w)));
        slots.area = { state: "ambiguous", candidates: cands.map((a) => ({ type: ix.area.icb[a.id] ? "icb" : "trust", id: a.id })), term: broad.join(" ") };
      } else if (eng.length) slots.area = { state: "ok", value: { type: "england" }, from: eng[0].text };
      else slots.area = { state: "missing" };
    }

    // Month: a named month (with a year, or "may" only with one), or the latest by default, shown explicitly
    const sp = slots.sp.state === "ok" ? ix.sp[slots.sp.value] : null;
    const have = sp ? sp.months : ix.months;
    let mentioned = null;
    for (let i = 0; i < tok.length; i++) {
      if (used[i]) continue;
      const mn = L.months[tok[i]], yr = /^(20\d\d)$/.test(tok[i + 1] || "") ? tok[i + 1] : null;
      if (mn && (yr || tok[i] !== "may")) { mentioned = { mn, yr, text: tok.slice(i, yr ? i + 2 : i + 1).join(" ") }; break; }
      if (/^(20\d\d)$/.test(tok[i]) && !mentioned) mentioned = { mn: null, yr: tok[i], text: tok[i] };
      if (["latest", "newest"].includes(tok[i])) mentioned = { latest: true, text: tok[i] };
    }
    if (!mentioned || mentioned.latest) slots.month = { state: "ok", value: have[have.length - 1], defaulted: !mentioned, from: mentioned ? mentioned.text : null };
    else {
      const m = mentioned.mn && mentioned.yr ? `${mentioned.yr}-${String(mentioned.mn).padStart(2, "0")}` : null;
      const cands = have.filter((x) => (!mentioned.mn || +x.slice(5) === mentioned.mn) && (!mentioned.yr || x.slice(0, 4) === mentioned.yr));
      if (m && have.includes(m)) slots.month = { state: "ok", value: m, from: mentioned.text };
      else if (m || !cands.length) slots.month = { state: "ambiguous", candidates: have.slice().reverse(), term: mentioned.text, note: `There's no cut for ${mentioned.text}. Months that exist: ${monthLabel(have[0])} to ${monthLabel(have[have.length - 1])}.` };
      else slots.month = { state: "ambiguous", candidates: cands.reverse(), term: mentioned.text };
    }

    const q = { sp: slots.sp.value || null, measure: slots.measure.value || null, area: slots.area.value || null, month: slots.month.value || null };
    const recognised = ["sp", "measure", "area"].some((k) => slots[k].state !== "missing");
    const status = personal ? "personal" : !recognised ? "none" : Object.values(slots).every((s) => s.state === "ok") ? "full" : "partial";
    return { status, q, slots, text };
  }

  // ---------------------------------------------------------------- arrival, visitor token and events
  const VIA_RE = /^[a-z0-9][a-z0-9-]{0,60}$/;
  function arrival() {
    const fromUrl = new URLSearchParams(location.search).get("via");
    let via = store.get("tw.via", true);
    if (fromUrl && VIA_RE.test(fromUrl) && !via) { via = fromUrl; store.set("tw.via", via, true); }
    if (!via) { store.set("tw.via", "", true); via = ""; }
    return { via, arrival: via ? "post" : "direct" };   // direct visitors are never given a post tag
  }
  const token = () => store.get("tw.token") || null;
  const email = () => store.get("tw.email") || null;
  // The page a visitor is on, for events and forms. Never the question box's text: a typed question can be personal.
  const viewPath = () => { const u = new URLSearchParams(location.search); u.delete("q"); const qs = u.toString(); return location.pathname + (qs ? `?${qs}` : ""); };
  if (typeof location !== "undefined" && !store.get("tw.first", true)) store.set("tw.first", viewPath(), true);

  const encode = (d) => new URLSearchParams(Object.entries(d).filter(([, v]) => v != null)).toString();
  // Retired with the gate and the per-event forms: the explorer at /data/ sends its events through event-log. These
  // pages are kept live, unlinked, and collect nothing, so both functions only resolve.
  function postForm() { return Promise.resolve(); }
  function logEvent() { return Promise.resolve(); }
  function postFormRetired(name, data) {
    const a = arrival();
    const body = { "form-name": name, ...data, via: a.via, arrival: a.arrival, "bot-field": "" };
    if (name !== "persona" && name !== "signup") body.visitor_token = token() || "";
    return fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: encode(body), keepalive: true })
      .then((r) => { if (!r.ok) throw new Error(r.status); return r; });
  }
  // One JSON event per thing a visitor does; the token only exists after they volunteer an email, and the email never travels
  function logEventRetired(type, detail = {}) {
    const a = arrival();
    const ev = { type, token: token(), view: detail.view || viewPath(), via: a.via, arrival: a.arrival, ts: new Date().toISOString() };
    if (detail.outcome) ev.outcome = detail.outcome;
    if (detail.trigger) ev.trigger = detail.trigger;
    return fetch(EVENT_URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(ev), keepalive: true }).catch(() => {});
  }

  // A miss: the question text only when it reads as a population question, with anything identifying stripped
  function logMiss(kind, text) {
    const clean = kind === "personal" ? "" : String(text || "")
      .replace(/[^\s@]+@[^\s@]+/g, "[email]").replace(/\+?\d[\d\s-]{8,}\d/g, "[number]")
      .replace(/\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b/gi, "[postcode]").slice(0, 300);
    postForm("miss", { type: kind, question: clean }).catch(() => {});
    logEvent("miss");
  }

  // ---------------------------------------------------------------- the gate
  function sessionCuts() {
    let sid = store.get("tw.sid", true);
    if (!sid) { sid = Math.random().toString(36).slice(2); store.set("tw.sid", sid, true); }
    const s = store.get("tw.cuts");
    return s && s.sid === sid ? s : { sid, keys: [] };
  }
  // Is this cut free? Records it if so. "new-cut" means the gate should fire before it renders.
  function gateFor(q, postCutKeys) {
    if (email()) return null;
    const s = sessionCuts(), key = cutKey(q);
    if (s.keys.includes(key)) return null;
    if (GATE_TRIGGER === "explore-and-save" && s.keys.length && !postCutKeys.includes(key)) return "new-cut";
    s.keys.push(key);
    store.set("tw.cuts", s);
    return null;
  }
  function admit(q) { const s = sessionCuts(); if (!s.keys.includes(cutKey(q))) { s.keys.push(cutKey(q)); store.set("tw.cuts", s); } }

  // Opens the gate. Resolves true once signed up (and past the persona step), false if the visitor steps away.
  function openGate(trigger, privacyUrl) {
    return new Promise((resolve) => {
      const d = document.createElement("dialog");
      d.className = "gate card";
      d.setAttribute("aria-labelledby", "gate-h");
      d.innerHTML = `<form class="gate-form" novalidate>
        <p class="eyebrow">Keep going</p>
        <h2 id="gate-h">Save this view. Keep exploring.</h2>
        <p>The first answer is always free. To save views and run your own cuts, leave one email. No password, no account.</p>
        <label class="f" for="gate-email">Email</label>
        <input id="gate-email" name="email" type="email" autocomplete="email" required inputmode="email">
        <p class="err" id="gate-err" role="alert"></p>
        <label class="tick"><input type="checkbox" name="substack"> <span>Also send me The Waiting Times on Substack - new posts, about twice a month. Unsubscribe any time.</span></label>
        <p class="hp"><label>Leave this empty <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>
        <div class="buttons"><button class="btn" type="submit">Continue</button><button class="btn ghost" type="button" data-close>Not now</button></div>
        <p class="small">We only use your email for this. <a href="${esc(privacyUrl)}">Privacy</a></p>
      </form>`;
      document.body.appendChild(d);
      let done = false;
      const finish = (ok) => {
        if (done) return;
        done = true;
        if (!ok) { postForm("gate-ping", { trigger, outcome: "abandoned", view: viewPath() }).catch(() => {}); logEvent("gate", { trigger, outcome: "abandoned" }); }
        window.removeEventListener("pagehide", onHide);
        d.close(); d.remove();
        resolve(ok);
      };
      const onHide = () => finish(false);
      window.addEventListener("pagehide", onHide);
      d.addEventListener("cancel", (e) => { e.preventDefault(); finish(false); });
      d.querySelector("[data-close]").addEventListener("click", () => finish(false));
      const form = d.querySelector("form");
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const input = form.email, err = d.querySelector("#gate-err");
        if (!input.checkValidity() || !input.value.trim()) { err.textContent = "Enter an email address, like name@example.com."; input.setAttribute("aria-invalid", "true"); input.focus(); return; }
        const btn = form.querySelector("[type=submit]");
        btn.disabled = true;
        const addr = input.value.trim(), vt = crypto.randomUUID();
        try {
          await postForm("signup", { email: addr, substack_opt_in: form.substack.checked ? "yes" : "no", first_view: store.get("tw.first", true) || viewPath(), visitor_token: vt, "bot-field": form["bot-field"].value });
        } catch (x) { btn.disabled = false; err.textContent = "That didn't send. Try again?"; return; }
        store.set("tw.email", addr);
        store.set("tw.token", vt);
        document.cookie = `tw_vt=${vt}; Max-Age=31536000; Path=/; SameSite=Lax${location.protocol === "https:" ? "; Secure" : ""}`;
        postForm("gate-ping", { trigger, outcome: "completed", view: viewPath() }).catch(() => {});
        logEvent("gate", { trigger, outcome: "completed" });
        logEvent("signup");
        persona(d, addr, () => finish(true));
      });
      postForm("gate-ping", { trigger, outcome: "shown", view: viewPath() }).catch(() => {});
      logEvent("gate", { trigger, outcome: "shown" });
      d.showModal();
    });
  }

  function persona(d, addr, next) {
    const opts = ["Health journalist", "I work in the NHS", "Clinician", "Patient", "Just curious"];
    d.innerHTML = `<div class="gate-form">
      <p class="eyebrow">Nearly done</p>
      <h2 id="gate-h" tabindex="-1">What brings you here?</h2>
      <p>One tap. It tells us who the tool is really for - nothing else changes, and it's how we learn who the community actually is.</p>
      <div class="pills">${opts.map((o) => `<button class="pill" type="button">${esc(o)}</button>`).join("")}</div>
      <p><button class="linkish" type="button" data-skip>Skip</button></p>
      <p class="done-msg" role="status"></p></div>`;
    d.querySelector("#gate-h").focus();
    const end = () => {
      d.querySelector(".done-msg").textContent = `You're set as ${addr} - saved views live under this email on this device.`;
      d.querySelectorAll("button").forEach((b) => (b.disabled = true));
      setTimeout(next, 1600);
    };
    d.querySelectorAll(".pill").forEach((b) => b.addEventListener("click", () => {
      postForm("persona", { email: addr, persona: b.textContent, view: viewPath() }).catch(() => {});
      end();
    }));
    d.querySelector("[data-skip]").addEventListener("click", end);
  }

  // ---------------------------------------------------------------- saved views (this device, under the saved email)
  const savedKey = () => `tw.saved:${email()}`;
  const listSaved = () => (email() ? store.get(savedKey()) || [] : []);
  function saveView(item) {
    const list = listSaved().filter((x) => x.url !== item.url);
    list.unshift({ ...item, savedAt: new Date().toISOString() });
    store.set(savedKey(), list.slice(0, 100));
  }

  root.TW = { GATE_TRIGGER, PULSE_MIN, esc, store, fmt, monthLabel, monthShort, loadIndex, loadCut, loadPosts, loadPulse,
    normalise, problems, resolveWithCut, toUrl, cutKey, areaName, describe, parse, norm, arrival, token, email, postForm, logEvent,
    logMiss, gateFor, admit, openGate, listSaved, saveView, prepareIndex };
})(typeof window !== "undefined" ? window : globalThis);
