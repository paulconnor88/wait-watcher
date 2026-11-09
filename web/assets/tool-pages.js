// /data/ (home and typed search), /data/explore/, /data/build/ and /data/saved/. Every route ends in the same Query and
// the same TW.toUrl(), so the same four slots give the same view URL whichever way in.
(async function () {
  "use strict";
  const main = document.querySelector("[data-tool-page]");
  if (!main) return;
  const page = main.dataset.toolPage;
  const { esc, monthLabel } = TW;
  TW.arrival();
  if (page === "saved") return saved();
  let ix;
  try { ix = await TW.loadIndex(); } catch (e) { main.insertAdjacentHTML("beforeend", `<p class="note">The data didn't load. Refresh to try again.</p>`); return; }
  const latest = (slug) => ix.sp[slug].months.slice(-1)[0];
  const opt = (v, label, on, dis) => `<option value="${esc(v)}"${on ? " selected" : ""}${dis ? " disabled" : ""}>${esc(label)}</option>`;
  const areaKey = (a) => (!a ? "" : a.type === "england" ? "england" : `${a.type}:${a.id}`);
  const areaFrom = (k) => (!k ? null : k === "england" ? { type: "england" } : { type: k.split(":")[0], id: k.slice(k.indexOf(":") + 1) });
  const areaOptions = (sel, { trusts = true } = {}) => `${opt("", "Choose where", !sel)}${opt("england", "All of England", sel && sel.type === "england")}
    <optgroup label="NHS areas">${ix.areas.icb.map((a) => opt(`icb:${a.id}`, a.name, areaKey(sel) === `icb:${a.id}`)).join("")}</optgroup>
    <optgroup label="Trusts${trusts ? "" : " (not for change over time)"}">${ix.areas.trust.map((a) => opt(`trust:${a.id}`, a.name, areaKey(sel) === `trust:${a.id}`, !trusts)).join("")}</optgroup>`;
  const monthOptions = (slug, sel, trend) => {
    const ms = slug ? ix.sp[slug].months : ix.months, last = ms[ms.length - 1];
    return opt(last, `Latest available (${monthLabel(last)})`, !sel || sel === last) +
      ms.slice(0, -1).reverse().map((m) => opt(m, monthLabel(m), m === sel, trend && m === ms[0])).join("");
  };
  ({ home, explore, build })[page]();

  // ================================================================ home: the question box
  function home() {
    const form = document.getElementById("ask"), box = document.getElementById("q"), out = document.getElementById("answer");
    let current = null;   // { text, slots, q }

    document.querySelectorAll("[data-suggest]").forEach((b) => b.addEventListener("click", () => { box.value = b.dataset.suggest; ask(); }));
    form.addEventListener("submit", (e) => { e.preventDefault(); ask(); });
    window.addEventListener("popstate", restore);
    restore();

    function restore() {
      const st = history.state, fromUrl = new URLSearchParams(location.search).get("q");
      if (st && st.text) { box.value = st.text; current = st; return show(); }
      if (fromUrl) { box.value = fromUrl; ask(); }   // from the builder's "edit as a typed question"
    }

    function ask() {
      const text = box.value.trim();
      if (!text) { box.focus(); return; }
      const r = TW.parse(ix, text);
      current = { text, status: r.status, slots: r.slots, q: r.q };
      history.replaceState(current, "", "/data/");   // the draft lives in history, never in the URL
      if (r.status === "none") TW.logMiss("none", text);
      if (r.status === "personal") TW.logMiss("personal", "");
      show(true);
    }

    function show(focus) {
      const c = current;
      if (c.status === "none") out.innerHTML = noMatch();
      else if (c.status === "personal") out.innerHTML = personal(c);
      else out.innerHTML = interpretation(c);
      wire();
      if (focus) out.querySelector("h2")?.focus();
    }

    function noMatch() {
      return `<section class="card answer" aria-labelledby="ans-h"><h2 id="ans-h" tabindex="-1">I can't answer that yet.</h2>
        <p>${esc(document.getElementById("capability").textContent)}</p><p>Questions it can answer:</p>${suggestions()}</section>`;
    }
    const suggestions = () => `<ul class="chips">${ix.suggested.map((s) => `<li><button class="chip" type="button" data-ask="${esc(s.text)}">${esc(s.text)}</button></li>`).join("")}</ul>`;

    function personal(c) {
      // A clearly different, population-level question from what was recognised, or the first suggestion
      const area = c.slots.area.state === "ok" ? c.slots.area.value : null;
      const sp = c.slots.sp.state === "ok" ? c.slots.sp.value : area && ix.sp["all-treatments"] ? "all-treatments" : null;
      const alt = sp ? TW.describe(ix, TW.normalise(ix, { sp, measure: "median", area: area || { type: "england" } })) : ix.suggested[0].text;
      return `<section class="card answer" aria-labelledby="ans-h"><h2 id="ans-h" tabindex="-1">This tool answers questions about everyone on the list, not one person's wait.</h2>
        <p>It reads NHS England's published figures for whole treatments, areas and trusts. It can't say when someone will be seen.</p>
        <p>A question it can answer:</p><ul class="chips"><li><button class="chip" type="button" data-ask="${esc(alt)}">${esc(alt)}</button></li></ul>
        <p class="patient-line">On a waiting list yourself? <a href="${esc(main.dataset.patient)}">Find where you could be seen sooner</a></p></section>`;
    }

    // The interpretation step: every slot as recognised, each one editable; anything missing or ambiguous is asked
    function interpretation(c) {
      const s = c.slots, q = c.q;
      const row = (key, label, body) => `<div class="slot ${s[key].state}"><dt>${label}</dt><dd>${body}</dd></div>`;
      const from = (k) => (s[k].state === "ok" && s[k].from ? `<span class="from">from "${esc(s[k].from)}"</span>` : "");
      const askSlot = (k, question, cands, labelOf, picker) => `<fieldset class="ask-slot"><legend>${esc(question)}</legend>
        ${s[k].note ? `<p class="small">${esc(s[k].note)}</p>` : ""}
        <div class="pills">${cands.slice(0, 12).map((x) => `<button class="pill" type="button" data-pick="${k}" data-value="${esc(typeof x === "object" ? areaKey(x) : x)}">${esc(labelOf(x))}</button>`).join("")}</div>
        ${picker ? `<label class="f" for="pick-${k}">${cands.length > 12 ? "Or choose from the full list" : "Or choose another"}</label>${picker}` : ""}</fieldset>`;
      const areaLabel = (a) => (a.type === "england" ? "All of England" : `${TW.areaName(ix, a)} (${a.type === "trust" ? "trust" : "NHS area"})`);

      const spBody = s.sp.state === "ok" ? `<label class="vh" for="slot-sp">Treatment</label><select id="slot-sp" data-slot="sp">${ix.specialties.map((x) => opt(x.slug, x.name, x.slug === q.sp)).join("")}</select>${from("sp")}`
        : askSlot("sp", s.sp.state === "missing" ? "Which treatment?" : `Which treatment do you mean by "${s.sp.term}"?`, s.sp.state === "missing" ? ix.specialties.map((x) => x.slug) : s.sp.candidates, (x) => ix.sp[x].name,
          s.sp.state === "missing" ? null : `<select id="pick-sp" data-slot="sp">${opt("", "Choose a treatment", true)}${ix.specialties.map((x) => opt(x.slug, x.name)).join("")}</select>`);
      const mBody = s.measure.state === "ok" ? `<label class="vh" for="slot-measure">Measure</label><select id="slot-measure" data-slot="measure">${ix.measures.map((m) => opt(m.id, m.label, m.id === q.measure)).join("")}</select>${from("measure")}`
        : askSlot("measure", s.measure.state === "missing" ? "What do you want to know?" : `Which do you mean by "${s.measure.term}"?`, s.measure.state === "missing" ? ix.measures.map((m) => m.id) : s.measure.candidates, (x) => ix.measure[x].builder);
      const aBody = s.area.state === "ok" ? `<label class="vh" for="slot-area">Where</label><select id="slot-area" data-slot="area">${areaOptions(q.area, { trusts: q.measure !== "trend" })}</select>${from("area")}`
        : askSlot("area", s.area.state === "missing" ? "Where?" : `Which organisation do you mean by "${s.area.term}"?`,
          s.area.state === "missing" ? [{ type: "england" }] : s.area.candidates, areaLabel, `<select id="pick-area" data-slot="area">${areaOptions(null, { trusts: q.measure !== "trend" })}</select>`);
      const mo = s.month;
      const moBody = mo.state === "ok" ? `<label class="vh" for="slot-month">Month</label><select id="slot-month" data-slot="month">${monthOptions(q.sp, q.month, q.measure === "trend")}</select>${mo.defaulted ? "" : from("month")}`
        : askSlot("month", mo.note || `Which month do you mean by "${mo.term}"?`, mo.candidates, (m) => monthLabel(m));

      return `<section class="card answer interp" aria-labelledby="ans-h">
        <h2 id="ans-h" tabindex="-1">${c.status === "full" ? "Here's how this reads your question" : "Nearly there: one thing to check"}</h2>
        <p class="asked">"${esc(c.text)}"</p>
        <dl class="slots">${row("sp", "Treatment", spBody)}${row("measure", "Measure", mBody)}${row("area", "Where", aBody)}${row("month", q.measure === "trend" ? "Up to" : "Month", moBody)}</dl>
        <p class="problem" id="problem" role="status"></p>
        <div class="buttons"><button class="btn" type="button" id="run" disabled>Show this finding</button></div></section>`;
    }

    function wire() {
      out.querySelectorAll("[data-ask]").forEach((b) => b.addEventListener("click", () => { box.value = b.dataset.ask; ask(); box.scrollIntoView({ block: "nearest" }); }));
      const set = (k, v) => {
        const c = current;
        if (k === "area") v = areaFrom(v);
        if (!v) return;
        c.q = { ...c.q, [k]: v };
        c.slots = { ...c.slots, [k]: { state: "ok", value: v, from: null } };
        if (k === "sp" && c.slots.month.state === "ok" && (c.slots.month.defaulted || !ix.sp[v].months.includes(c.q.month))) { c.q.month = latest(v); c.slots.month = { state: "ok", value: c.q.month, defaulted: true }; }
        if (k === "sp" && c.slots.month.state !== "ok") c.slots.month = { ...c.slots.month, candidates: ix.sp[v].months.slice().reverse() };
        c.status = Object.values(c.slots).every((x) => x.state === "ok") ? "full" : "partial";
        history.replaceState(c, "", location.href);
        show();
        out.querySelector(`[data-slot="${k}"]`)?.focus();
      };
      out.querySelectorAll("[data-pick]").forEach((b) => b.addEventListener("click", () => set(b.dataset.pick, b.dataset.value)));
      out.querySelectorAll("select[data-slot]").forEach((sel) => sel.addEventListener("change", () => set(sel.dataset.slot, sel.value)));
      const run = out.querySelector("#run");
      if (run && current.status === "full") enable(run);
    }

    async function enable(run) {
      const r = await TW.resolveWithCut(ix, TW.normalise(ix, current.q));
      const p = out.querySelector("#problem");
      if (!r.ok) { p.textContent = Object.values(r.problems).join(" "); return; }
      run.disabled = false; run.onclick = () => { location.href = r.url; };
      p.textContent = "";
    }
  }

  // ================================================================ Just exploring: three starting threads
  function explore() {
    const out = document.getElementById("explore");
    let thread = null, sp = null;
    render();
    function render() {
      const t = ix.explore.find((x) => x.id === thread);
      const q = t && sp ? TW.normalise(ix, { sp, measure: t.measure, area: { type: "england" } }) : null;
      const reason = (slug) => {
        const ms = ix.sp[slug].months;
        if (!ms.includes(ix.latestMonth)) return `No cut for ${ix.latestLabel}`;
        if (t && t.measure === "trend" && ms.length < 2) return "Only one month";
        return null;
      };
      out.innerHTML = `<ol class="steps">
        <li><h2>Pick a thread</h2><div class="threads">${ix.explore.map((x) => `<button type="button" class="thread card" data-thread="${x.id}" aria-pressed="${x.id === thread}"><strong>${esc(x.title)}</strong><span>${esc(x.line)}</span></button>`).join("")}</div></li>
        ${t ? `<li><h2>Then a treatment</h2><div class="pills">${ix.specialties.map((x) => { const r = reason(x.slug); return `<button type="button" class="pill" data-sp="${x.slug}" aria-pressed="${x.slug === sp}"${r ? ` disabled aria-describedby="why-${x.slug}"` : ""}>${esc(x.name)}${r ? `<span class="small" id="why-${x.slug}"> (${esc(r)})</span>` : ""}</button>`; }).join("")}</div></li>` : ""}
        ${q ? `<li><h2>Your starting cut</h2><dl class="cut card">
            <div><dt>Treatment</dt><dd>${esc(ix.sp[sp].name)}</dd></div>
            <div><dt>Measure</dt><dd>${esc(ix.measure[t.measure].label)}</dd></div>
            <div><dt>Geography</dt><dd>All of England, by NHS area</dd></div>
            <div><dt>${t.measure === "trend" ? "Period" : "Month"}</dt><dd>${t.measure === "trend" ? `${esc(ix.trendFromLabel)} to ${esc(monthLabel(q.month))}` : `Latest available (${esc(monthLabel(q.month))})`}</dd></div></dl>
            <div class="buttons"><a class="btn" href="${esc(TW.toUrl(q))}">Open this view</a></div></li>` : ""}
      </ol>`;
      out.querySelectorAll("[data-thread]").forEach((b) => b.addEventListener("click", () => { thread = b.dataset.thread; render(); out.querySelector("[data-sp]")?.focus(); }));
      out.querySelectorAll("[data-sp]").forEach((b) => b.addEventListener("click", () => { sp = b.dataset.sp; render(); out.querySelector(".cut")?.scrollIntoView({ block: "nearest" }); }));
    }
  }

  // ================================================================ Help me build a question: four slots, one resolver
  function build() {
    const out = document.getElementById("builder");
    const st = history.state || {};
    let q = st.q || { sp: null, measure: null, area: { type: "england" }, month: null }, kind = st.kind || "england";
    render();
    function render() {
      const trend = q.measure === "trend";
      if (trend && kind === "trust") { kind = "england"; q.area = { type: "england" }; }
      const sp = q.sp && ix.sp[q.sp];
      if (sp && (!q.month || !sp.months.includes(q.month))) q.month = latest(q.sp);
      out.innerHTML = `<form class="builder card" id="b-form" aria-label="Build a question">
        <fieldset><legend>1. What do you want to know?</legend><div class="seg" role="group" aria-label="Measure">${ix.measures.map((m) => `<button type="button" data-measure="${m.id}" aria-pressed="${m.id === q.measure}">${esc(m.builder)}</button>`).join("")}</div></fieldset>
        <fieldset><legend>2. Which treatment?</legend><label class="vh" for="b-sp">Treatment</label><select id="b-sp">${opt("", "Choose a treatment", !q.sp)}${ix.specialties.map((x) => opt(x.slug, x.name, x.slug === q.sp)).join("")}</select></fieldset>
        <fieldset><legend>3. Where?</legend><div class="seg" role="group" aria-label="Where">
            <button type="button" data-kind="england" aria-pressed="${kind === "england"}">All of England</button><button type="button" data-kind="icb" aria-pressed="${kind === "icb"}">An NHS area</button><button type="button" data-kind="trust" aria-pressed="${kind === "trust"}"${trend ? ' aria-disabled="true"' : ""}>A trust</button></div>
          ${trend ? `<p class="small">Change over time covers England and NHS areas; there are no trust series.</p>` : ""}
          ${kind === "icb" ? `<label class="f" for="b-area">NHS area</label><select id="b-area">${opt("", "Choose an NHS area", q.area.type !== "icb")}${ix.areas.icb.map((a) => opt(a.id, a.name, q.area.id === a.id)).join("")}</select>` : ""}
          ${kind === "trust" ? `<label class="f" for="b-area">Trust</label><select id="b-area">${opt("", "Choose a trust", q.area.type !== "trust")}${ix.areas.trust.map((a) => opt(a.id, a.name, q.area.id === a.id)).join("")}</select>` : ""}</fieldset>
        <fieldset><legend>4. ${trend ? "Up to which month?" : "Which month?"}</legend><label class="vh" for="b-month">Month</label><select id="b-month">${monthOptions(q.sp, q.month, trend)}</select>
          ${trend ? `<p class="small">The series runs from ${esc(ix.trendFromLabel)}, for England and each NHS area.</p>` : ""}</fieldset>
        </form>
        <section class="card live" aria-labelledby="live-h"><p class="eyebrow" id="live-h">Your question</p><p class="sentence" aria-live="polite">${esc(TW.describe(ix, q))}</p>
          <p><button type="button" class="linkish" id="b-edit">Edit as a typed question</button></p>
          <p class="problem" id="b-problem" role="status"></p>
          <div class="buttons"><button class="btn" type="button" id="b-run" disabled>Show this finding</button></div></section>`;
      const keep = () => history.replaceState({ q, kind }, "", location.href);
      out.querySelectorAll("[data-measure]").forEach((b) => b.addEventListener("click", () => { q.measure = b.dataset.measure; keep(); render(); out.querySelector(`[data-measure="${q.measure}"]`).focus(); }));
      out.querySelectorAll("[data-kind]").forEach((b) => b.addEventListener("click", () => {
        if (b.getAttribute("aria-disabled")) return;
        kind = b.dataset.kind; q.area = kind === "england" ? { type: "england" } : { type: kind, id: null }; keep(); render();
        (out.querySelector("#b-area") || out.querySelector(`[data-kind="${kind}"]`)).focus();
      }));
      out.querySelector("#b-sp").addEventListener("change", (e) => { q.sp = e.target.value || null; q.month = q.sp ? latest(q.sp) : null; keep(); render(); out.querySelector("#b-sp").focus(); });
      out.querySelector("#b-area")?.addEventListener("change", (e) => { q.area = { type: kind, id: e.target.value || null }; keep(); render(); out.querySelector("#b-area").focus(); });
      out.querySelector("#b-month").addEventListener("change", (e) => { q.month = e.target.value; keep(); render(); out.querySelector("#b-month").focus(); });
      // Editing the sentence moves to typed search, with the text carried over
      out.querySelector("#b-edit").addEventListener("click", () => { location.href = `/data/?q=${encodeURIComponent(TW.describe(ix, q))}`; });
      check();
    }
    async function check() {
      const run = out.querySelector("#b-run"), p = out.querySelector("#b-problem");
      const nq = TW.normalise(ix, { ...q, area: q.area && (q.area.type === "england" || q.area.id) ? q.area : null });
      const r = await TW.resolveWithCut(ix, nq);
      if (!r.ok) { p.textContent = Object.values(r.problems)[0]; return; }
      p.textContent = "";
      run.disabled = false; run.onclick = () => { location.href = r.url; };
    }
  }

  // ================================================================ saved views (this device only)
  function saved() {
    const out = document.getElementById("saved");
    const who = TW.email(), list = TW.listSaved();
    if (!who) { out.innerHTML = `<p>Nothing saved on this device yet. Save a view from any finding and it appears here.</p><p><a class="btn" href="/data/">Ask a question</a></p>`; return; }
    out.innerHTML = `<p class="muted">Saved under ${esc(who)}, on this device only. There's no account: another device keeps its own list.</p>` +
      (list.length ? `<ol class="saved-list">${list.map((v) => `<li class="card"><p class="sentence">${esc(v.sentence)}</p><p class="small">${esc(v.title)} - data to ${esc(v.month)}</p><p><a href="${esc(v.url)}">Open the live view</a></p></li>`).join("")}</ol>`
        : `<p>No saved views yet. Use "Save this view" on any finding.</p><p><a class="btn" href="/data/">Ask a question</a></p>`);
  }
})();
