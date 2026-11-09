// /data/view/: the finding view. Reads the query string, loads one cut file, and shows the sentence, one chart (four
// views), the cite-this card and the posts that used the view. Every filter change is a new URL. Superseded by the
// explorer at /data/; kept live, unlinked, with nothing collected (no gate, no Save, no pulse, no events).
(async function () {
  "use strict";
  const root = document.getElementById("view");
  if (!root) return;
  const { esc, fmt, monthLabel, monthShort } = TW;
  const C = { card: "#FBF8F2", ink: "#1F2A26", ink2: "#5F5E5A", ink3: "#6A6963", line: "#D3D1C7", paper: "#F7F1E6", green: "#2F6B4F", clay: "#D85A30", clayInk: "#B04A26", grey: "#B4B2A9" };
  const DAGGER = "†", DOUBLE = "‡", SECT = "§";
  const NOTE_SUPPRESSED = "Fewer than five people. Suppressed, not zero - small numbers can identify patients and mislead.";
  const privacy = root.dataset.privacy || "/";

  let ix, posts, pulse;
  try { [ix, posts, pulse] = await Promise.all([TW.loadIndex(), TW.loadPosts(), TW.loadPulse()]); }
  catch (e) { root.innerHTML = `<p class="note">The data didn't load. Refresh to try again.</p>`; return; }
  const postCutKeys = posts.posts.filter((p) => p.view).map((p) => TW.cutKey(p.view));
  TW.arrival();

  // ---------------------------------------------------------------- state <-> URL
  function fromUrl() {
    const u = new URLSearchParams(location.search);
    const by = u.get("by") || (u.get("area") && TW_isTrust(u.get("area")) ? "trust" : "icb");
    const area = u.get("area") ? { type: by === "trust" ? "trust" : "icb", id: u.get("area") } : { type: "england" };
    return { sp: u.get("sp"), measure: u.get("measure"), month: u.get("month"), by, area, chart: u.get("chart") || null, via: u.get("via") };
  }
  const TW_isTrust = (id) => !!ix.area.trust[id];
  const urlOf = (s) => TW.toUrl(s, { by: s.by, chart: s.chart, via: s.via });
  const canonical = (s) => TW.toUrl(s, { by: s.by });
  const absolute = (path) => location.origin + path;

  let state = null, cut = null, current = null, filtersOpen = false;   // a phone keeps the filters open once opened
  window.addEventListener("popstate", () => go(fromUrl(), { push: false }));

  async function go(next, { push = true } = {}) {
    // Missing month: the latest, written into the URL, so the month is always explicit
    if (next.sp && ix.sp[next.sp] && !next.month) { next.month = ix.sp[next.sp].months.slice(-1)[0]; history.replaceState(null, "", urlOf(next)); }
    const problem = check(next);
    if (problem) { showProblem(problem); state = next; return; }
    // No gate any more (the explorer at /data/ replaced this page): every view is open
    if (push && state) history.pushState(null, "", urlOf(next));
    state = next;
    await render(next);
  }

  // Never guess: a bad or missing slot says what exists instead
  function check(s) {
    const sp = ix.sp[s.sp];
    if (!sp) return { title: "There's no checked cut for that treatment.", links: ix.specialties.map((x) => [x.name, TW.toUrl({ ...s, sp: x.slug, month: x.months.slice(-1)[0], area: { type: "england" } }, { by: "icb" })]) };
    if (!ix.measure[s.measure]) return { title: "Choose what to measure.", links: ix.measures.map((m) => [m.label, TW.toUrl({ ...s, measure: m.id }, { by: m.id === "trend" ? "icb" : s.by })]) };
    if (!["icb", "trust"].includes(s.by)) return { title: "Group by NHS area or by trust.", links: ix.groupings.map((g) => [g.plural, TW.toUrl(s, { by: g.id })]) };
    if (!sp.months.includes(s.month)) return { title: `There's no ${sp.name.toLowerCase()} cut for ${/^\d{4}-\d\d$/.test(s.month) ? monthLabel(s.month) : "that month"}. Months that exist:`, links: sp.months.slice().reverse().map((m) => [monthLabel(m), TW.toUrl({ ...s, month: m }, { by: s.by })]) };
    if (s.measure === "trend" && s.by === "trust") return { title: "Change over time covers England and NHS areas. There are no trust series in the checked cuts.", links: [["See it by NHS area", TW.toUrl({ ...s, area: { type: "england" } }, { by: "icb" })]] };
    if (s.measure === "trend" && s.month === sp.months[0]) return { title: `A change needs two months. The series starts in ${monthLabel(sp.months[0])}.`, links: [[`Up to ${monthLabel(sp.months.slice(-1)[0])}`, TW.toUrl({ ...s, month: sp.months.slice(-1)[0] }, { by: s.by })]] };
    return null;
  }
  function showProblem(p) {
    root.innerHTML = `<section class="block"><h1>${esc(p.title)}</h1><ul class="chips">${p.links.map(([t, u]) => `<li><a class="chip" href="${esc(u)}">${esc(t)}</a></li>`).join("")}</ul>
      <p><a href="/data/">Ask a question instead</a></p></section>`;
    document.title = "Not found | The Waiting Times";
  }

  // ---------------------------------------------------------------- the page
  async function render(s) {
    try { cut = await TW.loadCut(s.sp, s.month); } catch (e) { return showProblem({ title: "That cut didn't load.", links: [["Try again", urlOf(s)]] }); }
    const rows = s.by === "trust" ? cut.byTrust : cut.byIcb;
    const sel = s.area.type === "england" ? null : rows.find((r) => r.id === s.area.id);
    if (s.area.type !== "england" && !sel) {
      return showProblem({ title: `${TW.areaName(ix, s.area)} has no ${cut.specialtyName.toLowerCase()} waits in ${cut.monthLabel}.`, links: [["See all of England", TW.toUrl({ ...s, area: { type: "england" } }, { by: s.by })]] });
    }
    const g = ix.grouping[s.by];
    const chart = s.chart && tabs(s).find((t) => t.id === s.chart && !t.off) ? s.chart : defaultTab(s);
    const f = finding(s, rows, sel, g);
    current = { s, f, chart };
    const post = posts.posts.find((p) => p.view && p.platforms.some((pl) => pl.via === s.via) && sameCut(p.view, s));
    const appears = posts.posts.filter((p) => p.view && sameCut(p.view, s));
    const title = `${cut.specialtyName}: ${ix.measure[s.measure].label.toLowerCase()}${sel ? ` ${s.by === "trust" ? "at" : "in"} ${sel.name}` : `, by ${s.by === "trust" ? "trust" : "NHS area"}`}`;
    document.title = `${title} | The Waiting Times`;
    const period = s.measure === "trend" ? `${monthLabel(cut.trendFrom)} to ${cut.monthLabel}` : `Data to ${cut.monthLabel}`;
    const pkey = canonical(s), pc = (pulse.counts || {})[pkey];

    root.innerHTML = `
      ${post ? `<aside class="from-post card" aria-label="From the post"><p><span class="tag">via ${esc(post.platforms.find((pl) => pl.via === s.via).name)}</span></p>
        <p><strong>From the post: ${esc(post.title)}</strong> - this is the exact cut of the data behind the story. Every control is live: pull the thread.</p></aside>` : ""}
      <header class="view-head"><h1>${esc(title)}</h1><p class="meta"><span class="dot" aria-hidden="true"></span>${esc(period)} - ${esc(cut.source)}</p></header>
      ${filters(s)}
      <section class="card finding" aria-labelledby="finding-eyebrow"><p class="eyebrow" id="finding-eyebrow">The finding</p>
        <p class="sentence">${f.html}</p><p class="support">${f.support}</p></section>
      <div class="tabs" role="group" aria-label="Chart views">${tabs(s).map((t) => `<button type="button" data-tab="${t.id}" aria-pressed="${t.id === chart}" ${t.off ? `aria-disabled="true" title="${esc(t.off)}"` : ""}>${esc(t.label)}</button>`).join("")}</div>
      <p class="small tab-note" id="tab-note" role="status"></p>
      <section class="card chart-card" aria-label="Chart"><div id="chart"></div><div class="notes" id="notes"></div></section>
      <section class="rows" id="rows" aria-label="${esc(g.plural)}, ranked"></section>
      <section class="card cite" aria-labelledby="cite-h"><p class="eyebrow" id="cite-h">Cite this</p>
        <blockquote id="cite-text">${esc(f.text)} - The Waiting Times, from NHS England RTT data</blockquote>
        <div class="buttons"><button class="btn" type="button" id="copy">Copy sentence + source</button><button class="btn ghost" type="button" id="png">Download chart as PNG</button></div>
        <p class="small credit">${esc(absolute(canonical(s)))} - data to ${esc(cut.monthLabel)} - credit The Waiting Times</p><p class="small" id="cite-status" role="status"></p></section>
      ${appears.length ? `<section class="appears" aria-labelledby="appears-h"><h2 id="appears-h">This view appears in:</h2><ul>${appears.map((p) => `<li><a href="${esc(p.read)}">${esc(p.title)}</a> <span class="small">${esc(p.dateLabel)}</span></li>`).join("")}</ul></section>` : ""}
      <section class="method small"><p><strong>How to read it.</strong> Waits, not people: one person can wait for more than one treatment. Waits are people still on the list at the end of the month.
        ${s.by === "icb" ? "NHS areas are where patients live (the integrated care board that pays for their care); England also counts care NHS England pays for directly." : "Trusts are NHS trusts; independent providers doing NHS work count in England and area totals but aren't listed."}
        The typical wait is the point half of waits had passed. Source: NHS England, Referral to Treatment waiting times, ${esc(cut.monthLabel)} (published ${esc(cut.sourcePublished ? monthLabel(cut.sourcePublished) : "")}). Open Government Licence v3.0.</p>
        <p><a href="/data/">Ask another question</a> · <a href="/data/archive/">Every post and its live view</a></p></section>`;

    wire(s);
    drawChart();
  }

  const sameCut = (v, s) => v.sp === s.sp && v.measure === s.measure && v.month === s.month && (v.by || "icb") === s.by;

  function filters(s) {
    const sp = ix.sp[s.sp], rows = (s.by === "trust" ? cut.byTrust : cut.byIcb).slice().sort((a, b) => a.name.localeCompare(b.name));
    const opt = (v, label, on, dis) => `<option value="${esc(v)}"${on ? " selected" : ""}${dis ? " disabled" : ""}>${esc(label)}</option>`;
    const summary = [sp.name, ix.measure[s.measure].label, ix.grouping[s.by].plural, monthLabel(s.month)].join(" · ");
    const open = window.matchMedia("(min-width: 720px)").matches || filtersOpen;
    return `<details class="filters-wrap card" id="filters-wrap"${open ? " open" : ""}><summary><span class="f">Filters</span> <span>${esc(summary)}</span> <span class="chg">Change</span></summary><form class="filters" id="filters" aria-label="Filters">
      <div><label class="f" for="f-sp">Treatment</label><select id="f-sp">${ix.specialties.map((x) => opt(x.slug, x.name, x.slug === s.sp)).join("")}</select></div>
      <div><label class="f" for="f-measure">Measure</label><select id="f-measure">${ix.measures.map((m) => opt(m.id, m.label + (m.id === "trend" && s.by === "trust" ? " (NHS areas only)" : ""), m.id === s.measure, m.id === "trend" && s.by === "trust")).join("")}</select></div>
      <div><label class="f" for="f-by">Group by</label><select id="f-by">${ix.groupings.map((g) => opt(g.id, g.plural[0].toUpperCase() + g.plural.slice(1) + (g.id === "trust" && s.measure === "trend" ? " (not for change over time)" : ""), g.id === s.by, g.id === "trust" && s.measure === "trend")).join("")}</select></div>
      <div><label class="f" for="f-month">${s.measure === "trend" ? "Up to" : "Month"}</label><select id="f-month">${sp.months.slice().reverse().map((m) => opt(m, monthLabel(m) + (m === sp.months.slice(-1)[0] ? " (latest)" : ""), m === s.month, s.measure === "trend" && m === sp.months[0])).join("")}</select></div>
      <div><label class="f" for="f-area">Highlight</label><select id="f-area">${opt("", s.by === "trust" ? "No trust (England)" : "No area (England)", s.area.type === "england")}${rows.map((r) => opt(r.id, r.name, r.id === s.area.id)).join("")}</select></div>
    </form></details>`;
  }

  function tabs(s) {
    return [
      { id: "latest", label: "Latest by board" },
      { id: "trend", label: "Trend", off: s.measure === "median" ? "Trend data covers waits over a year only." : null },
      { id: "trusts", label: "Compare trusts" },
      { id: "rank", label: "Rank all" },
    ];
  }
  const defaultTab = (s) => (s.measure === "trend" ? "trend" : s.by === "trust" ? "trusts" : "latest");

  // ---------------------------------------------------------------- the sentence (templates over values in the cut)
  function finding(s, rows, sel, g) {
    const sp = cut.specialtyName.toLowerCase(), e = cut.england, month = cut.monthLabel, plural = g.plural;
    const nRanked = cut.ranked[s.by][s.measure === "median" ? "median" : "over52w"];
    const rankKey = s.measure === "median" ? "rankMedian" : "rankOver52w";
    const ranked = rows.filter((r) => r[rankKey]).sort((a, b) => a[rankKey] - b[rankKey]);
    const top = ranked[0], bottom = ranked[ranked.length - 1];
    const Where = (r) => `${s.by === "trust" ? "At" : "In"} ${r.name}`;
    const where = (r) => `${s.by === "trust" ? "at" : "in"} ${r.name}`;
    const counts = (r) => `${fmt.n(r.over52w)} of ${fmt.n(r.total)} waits`;
    const rankText = (r, hi, lo) => !r[rankKey] ? (r.total != null && r.total < cut.rules.rankMin ? `not ranked: fewer than ${cut.rules.rankMin} waits${SECT}` : "not ranked")
      : r[rankKey] === 1 ? `the ${hi} of the ${nRanked} ${plural} ranked`
      : r[rankKey] === nRanked ? `the ${lo} of the ${nRanked} ${plural} ranked`
      : `the ${fmt.ordinal(r[rankKey])} ${hi} of the ${nRanked} ${plural} ranked`;
    const noFigure = (r, what) => (r.gap ? `${Where(r)} has no fair figure for ${what} in ${month}${DOUBLE}.` : `${Where(r)}, there were too few ${what} to report at the end of ${month}${DAGGER}.`);
    const extremes = top && bottom && top !== bottom;
    let text, support;

    if (s.measure === "over52w") {
      const supE = `England: ${fmt.pct(e.over52wPct)} - ${counts(e)}.`;
      if (sel && sel.over52w != null) {
        text = `${Where(sel)}, ${fmt.oneIn(sel)} ${sp} waits had passed a year at the end of ${month} - ${fmt.n(sel.over52w)} waits. Across England it was ${fmt.oneIn(e)}.`;
        support = `${sel.name}: ${fmt.pct(sel.over52wPct)} (${counts(sel)}), ${rankText(sel, "highest share", "lowest share")}. ${supE}`;
      } else if (sel) {
        text = `${noFigure(sel, `${sp} waits over a year`)} Across England, ${fmt.oneIn(e)} had passed a year.`;
        support = supE;
      } else {
        text = `Across England, ${fmt.oneIn(e)} ${sp} waits had passed a year at the end of ${month} - ${fmt.n(e.over52w)} waits.` +
          (extremes ? ` ${Where(top)}, the highest share of the ${nRanked} ${plural} ranked, it was ${fmt.oneIn(top)}; ${where(bottom)}, the lowest, ${fmt.oneIn(bottom)}.` : "");
        support = supE + (extremes ? ` ${top.name}: ${fmt.pct(top.over52wPct)} (${counts(top)}). ${bottom.name}: ${fmt.pct(bottom.over52wPct)} (${counts(bottom)}).` : "");
      }
    } else if (s.measure === "median") {
      const supE = `England: a typical wait of ${fmt.weeks(e.medianWeeks)}, across ${fmt.n(e.total)} waits.`;
      if (sel && sel.medianWeeks != null) {
        text = `${Where(sel)}, half of ${sp} waits had lasted ${fmt.weeks(sel.medianWeeks)} or more at the end of ${month}. Across England it was ${fmt.weeks(e.medianWeeks)}.`;
        support = `${sel.name}: ${fmt.n(sel.total)} waits, ${rankText(sel, "longest typical wait", "shortest typical wait")}. ${supE}`;
      } else if (sel) {
        text = `${noFigure(sel, `${sp} waits`)} Across England, half had lasted ${fmt.weeks(e.medianWeeks)} or more.`;
        support = supE;
      } else {
        text = `Across England, half of ${sp} waits had lasted ${fmt.weeks(e.medianWeeks)} or more at the end of ${month}.` +
          (extremes ? ` ${Where(top)}, the longest typical wait of the ${nRanked} ${plural} ranked, it was ${fmt.weeks(top.medianWeeks)}; ${where(bottom)}, the shortest, ${fmt.weeks(bottom.medianWeeks)}.` : "");
        support = supE;
      }
    } else {
      const series = (scope) => cut.trend.filter((t) => t.scope === scope);
      const ends = (scope) => { const ss = series(scope); return [ss[0], ss[ss.length - 1]]; };
      const val = (t) => (!t || t.over52wPct == null ? (t && t.gap ? `no fair figure${DOUBLE}` : `too few to report${DAGGER}`) : fmt.pct(t.over52wPct));
      const [e0, e1] = ends("england");
      const first = monthLabel(e0.month), last = monthLabel(e1.month);
      if (sel) {
        const [a0, a1] = ends(`icb:${sel.id}`);
        text = `In ${sel.name}, ${val(a0)} of ${sp} waits had passed a year at the end of ${first}, and ${val(a1)} at the end of ${last}. Across England: ${val(e0)}, then ${val(e1)}.`;
      } else {
        text = `Across England, ${val(e0)} of ${sp} waits had passed a year at the end of ${first}, and ${val(e1)} at the end of ${last}.`;
      }
      support = `England in ${last}: ${fmt.oneIn(e)} - ${counts(e)}.`;
    }
    // The dagger marks stay in the page; the copyable sentence spells them out
    const plain = text.replace(new RegExp(`[${DAGGER}${DOUBLE}${SECT}]`, "g"), "");
    return { text: plain, html: esc(text).replace(/[†‡§]/g, (m) => `<span class="dagger">${m}</span>`), support: esc(support).replace(/[†‡§]/g, (m) => `<span class="dagger">${m}</span>`) };
  }

  // ---------------------------------------------------------------- controls
  function wire(s) {
    const $ = (q) => root.querySelector(q);
    const change = (patch) => { filtersOpen = $("#filters-wrap").open; return go({ ...s, chart: null, ...patch }); };
    $("#f-sp").addEventListener("change", (e) => {
      const sp = ix.sp[e.target.value];
      change({ sp: sp.slug, month: sp.months.includes(s.month) ? s.month : sp.months.slice(-1)[0], area: { type: "england" } });
    });
    $("#f-measure").addEventListener("change", (e) => change({ measure: e.target.value }));
    $("#f-by").addEventListener("change", (e) => change({ by: e.target.value, area: { type: "england" } }));
    $("#f-month").addEventListener("change", (e) => change({ month: e.target.value }));
    $("#f-area").addEventListener("change", (e) => change({ area: e.target.value ? { type: s.by === "trust" ? "trust" : "icb", id: e.target.value } : { type: "england" } }));
    root.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => {
      const t = tabs(s).find((x) => x.id === b.dataset.tab);
      if (t.off) { $("#tab-note").textContent = t.off; return; }
      $("#tab-note").textContent = "";
      const next = { ...s, chart: t.id };
      history.replaceState(null, "", urlOf(next));
      state = next; current.chart = t.id; current.s = next;
      root.querySelectorAll("[data-tab]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      drawChart();
    }));
    $("#copy").addEventListener("click", async () => {
      const text = `${current.f.text} - The Waiting Times, from NHS England RTT data\n${absolute(TW.toUrl(s, { by: s.by, via: "cite" }))}\nData to ${cut.monthLabel}`;
      try { await navigator.clipboard.writeText(text); $("#cite-status").textContent = "Copied the sentence, the link and the data month."; }
      catch (e) { $("#cite-status").textContent = "Couldn't reach the clipboard: select the quote above and copy it."; }
      TW.logEvent("cite-copy");
    });
    $("#png").addEventListener("click", () => { exportPng(); TW.logEvent("cite-png"); });
    root.addEventListener("click", (e) => {
      const b = e.target.closest("[data-see-all]");
      if (b) root.querySelector('[data-tab="rank"]').click();
    });
  }

  // ---------------------------------------------------------------- charts (inline SVG, no library)
  let lastWidth = 0;
  window.addEventListener("resize", () => { const el = root.querySelector("#chart"); if (el && Math.abs(el.clientWidth - lastWidth) > 30) drawChart(); });

  function drawChart() {
    const { s, chart, f } = current, el = root.querySelector("#chart"), notes = root.querySelector("#notes");
    const W = Math.max(280, Math.min(el.clientWidth || 640, 900));
    lastWidth = W;
    const wide = W >= 600;
    const useTrend = s.measure === "trend";
    const key = s.measure === "median" ? "medianWeeks" : "over52wPct";
    const fv = s.measure === "median" ? fmt.weeks : fmt.pct;
    const rankKey = s.measure === "median" ? "rankMedian" : "rankOver52w";
    const label = ix.measure[s.measure === "trend" ? "over52w" : s.measure].label;
    let svg = "";
    if (chart === "trend") svg = lineChart(s, W, f.text);
    else if (chart === "latest" || chart === "trusts") {
      const rows = chart === "trusts" ? cut.byTrust : cut.byIcb;
      const hiId = s.area.type === "england" ? null : s.area.id;
      svg = barChart(rows, { key, fv, rankKey, hiId, W, limit: chart === "trusts" ? 15 : wide ? 99 : 12, eng: cut.england[key], title: `${cut.specialtyName}: ${label.toLowerCase()} by ${chart === "trusts" ? "trust" : "NHS area"}, ${cut.monthLabel}`, alt: f.text, group: chart === "trusts" ? "trusts" : "boards" });
    }
    el.innerHTML = chart === "rank" ? "" : svg;
    const rowsFor = s.by === "trust" ? cut.byTrust : cut.byIcb;
    root.querySelector("#rows").innerHTML = statRows(rowsFor, { key, fv, rankKey, all: chart === "rank", hiId: s.area.type === "england" ? null : s.area.id, group: s.by === "trust" ? "trusts" : "boards", trend: useTrend });
    const anyGap = cut.byIcb.some((r) => r.gap);
    notes.innerHTML = `<p class="small"><span class="dagger">${DAGGER}</span> ${esc(NOTE_SUPPRESSED)}</p>` +
      (anyGap ? `<p class="small"><span class="dagger">${DOUBLE}</span> No fair figure: more than ${cut.rules.gapLimitPct}% of this area's waits were at trusts that sent NHS England no figures that month.</p>` : "") +
      `<p class="small"><span class="dagger">${SECT}</span> Fewer than ${cut.rules.rankMin} waits: shown, not ranked.${chart === "trusts" ? "" : ""}</p>`;
  }

  function sorted(rows, key, rankKey) {
    const ranked = rows.filter((r) => r[rankKey]).sort((a, b) => a[rankKey] - b[rankKey]);
    const shown = rows.filter((r) => !r[rankKey] && r[key] != null).sort((a, b) => b[key] - a[key]);
    const none = rows.filter((r) => r[key] == null).sort((a, b) => a.name.localeCompare(b.name));
    return [...ranked, ...shown, ...none];
  }
  const tail = (r, key, rankKey) => (r[key] == null ? (r.gap ? `no fair figure${DOUBLE}` : `too few to report${DAGGER}`) : !r[rankKey] ? SECT : "");

  function barChart(rows, o) {
    let list = sorted(rows, o.key, o.rankKey);
    const total = list.length;
    if (list.length > o.limit) {
      const head = list.slice(0, o.limit), hi = list.find((r) => r.id === o.hiId);
      list = hi && !head.includes(hi) ? [...head, hi] : head;
    }
    const head = titleLines(o.title, o.W);
    const rowH = 40, top = head.h + 30, left = 0, right = 70, W = o.W;
    const cutShort = list.length < total;
    const H = top + list.length * rowH + 14 + (cutShort ? 22 : 0);
    const max = Math.max(o.eng || 0, ...list.map((r) => r[o.key] || 0)) * 1.08 || 1;
    const x = (v) => left + (v / max) * (W - left - right);
    const hiId = o.hiId || (list[0] && list[0][o.rankKey] === 1 ? list[0].id : null);
    const parts = [head.svg];
    if (o.eng != null) {
      const ex = x(o.eng);
      parts.push(`<line x1="${ex}" x2="${ex}" y1="${top - 12}" y2="${H - 8}" stroke="${C.green}" stroke-width="2" stroke-dasharray="4 3"/>`,
        `<text x="${Math.min(ex + 4, W - 110)}" y="${top - 16}" font-size="12" font-weight="700" fill="${C.green}">England ${esc(o.fv(o.eng))}</text>`);
    }
    list.forEach((r, i) => {
      const y = top + i * rowH, v = r[o.key], hi = r.id === hiId;
      parts.push(`<text x="0" y="${y + 12}" font-size="13" fill="${C.ink}"${hi ? ' font-weight="700"' : ""}>${esc(trim(r.name, W))}</text>`);
      if (v != null) {
        const w = Math.max(2, x(v) - left);
        parts.push(`<rect x="${left}" y="${y + 18}" width="${w}" height="12" rx="2" fill="${hi ? C.clay : r[o.rankKey] ? C.ink : C.grey}"><title>${esc(r.name)}: ${esc(o.fv(v))}</title></rect>`,
          `<text x="${left + w + 6}" y="${y + 29}" font-size="13" font-weight="700" fill="${hi ? C.clayInk : C.ink}">${esc(o.fv(v))}${tail(r, o.key, o.rankKey)}</text>`);
      } else {
        parts.push(`<text x="${left}" y="${y + 29}" font-size="13" fill="${C.ink3}">${esc(tail(r, o.key, o.rankKey))}</text>`);
      }
    });
    if (cutShort) parts.push(`<text x="0" y="${H - 8}" font-size="12" fill="${C.ink3}">Showing ${list.length} of ${total} ${esc(o.group)}, highest first. Rank all lists every one.</text>`);
    return svgWrap(W, H, o.alt, parts.join(""));
  }

  function lineChart(s, W, alt) {
    const months = ix.months.filter((m) => m <= cut.month);
    const scopes = {};
    cut.trend.forEach((t) => (scopes[t.scope] ||= {})[t.month] = t.over52wPct);
    const hiScope = s.area.type === "icb" ? `icb:${s.area.id}` : null;
    const vals = Object.values(scopes).flatMap((m) => Object.values(m)).filter((v) => v != null);
    const max = Math.max(...vals) * 1.08 || 1;
    const head = titleLines(`${cut.specialtyName}: share of waits over a year, ${monthShort(months[0])} to ${monthShort(cut.month)}`, W);
    const L = 44, R = 120, T = head.h + 24, B = 34, H = Math.round(Math.min(420, Math.max(260, W * 0.6))) + head.h - 18;
    const x = (i) => L + (i / Math.max(1, months.length - 1)) * (W - L - R), y = (v) => T + (1 - v / max) * (H - T - B);
    const path = (scope) => {
      let d = "", pen = false;
      months.forEach((m, i) => { const v = (scopes[scope] || {})[m]; if (v == null) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true; });
      return d;
    };
    const parts = [head.svg];
    const ticks = niceTicks(max);
    ticks.forEach((t) => parts.push(`<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" stroke="${C.line}"/>`, `<text x="${L - 6}" y="${y(t) + 4}" font-size="12" text-anchor="end" fill="${C.ink3}">${esc(fmt.pct(t))}</text>`));
    months.forEach((m, i) => { if (i === 0 || i === months.length - 1 || m.endsWith("-01")) parts.push(`<text x="${x(i)}" y="${H - 12}" font-size="12" text-anchor="${i === 0 ? "start" : i === months.length - 1 ? "end" : "middle"}" fill="${C.ink3}">${esc(monthShort(m))}</text>`); });
    Object.keys(scopes).filter((k) => k.startsWith("icb:") && k !== hiScope).forEach((k) => parts.push(`<path d="${path(k)}" fill="none" stroke="${C.grey}" stroke-width="1" opacity=".55"/>`));
    const end = (scope) => { for (let i = months.length - 1; i >= 0; i--) { const v = (scopes[scope] || {})[months[i]]; if (v != null) return { i, v }; } return null; };
    const labels = [];
    parts.push(`<path d="${path("england")}" fill="none" stroke="${C.green}" stroke-width="3" stroke-linejoin="round"/>`);
    const ee = end("england"); if (ee) labels.push({ y: y(ee.v), x: x(ee.i), text: `England ${fmt.pct(ee.v)}`, color: C.green });
    if (hiScope && scopes[hiScope]) {
      parts.push(`<path d="${path(hiScope)}" fill="none" stroke="${C.clay}" stroke-width="3" stroke-linejoin="round"/>`);
      const he = end(hiScope), name = ix.area.icb[s.area.id] ? ix.area.icb[s.area.id].name : s.area.id;
      if (he) labels.push({ y: y(he.v), x: x(he.i), text: `${trim(name, 520)} ${fmt.pct(he.v)}`, color: C.clayInk });
    }
    if (labels.length === 2 && Math.abs(labels[0].y - labels[1].y) < 16) { const [a, b] = labels[0].y < labels[1].y ? labels : [labels[1], labels[0]]; a.y -= 8; b.y += 8; }
    labels.forEach((l) => parts.push(`<text x="${l.x + 6}" y="${l.y + 4}" font-size="12" font-weight="700" fill="${l.color}">${esc(l.text)}</text>`));
    parts.push(`<text x="${L}" y="${T - 10}" font-size="12" fill="${C.ink3}">Grey: every other NHS area</text>`);
    return svgWrap(W, H, alt, parts.join(""));
  }

  function niceTicks(max) {
    const step = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20].find((s) => max / s <= 5) || 25;
    const out = [];
    for (let v = 0; v <= max + 1e-9; v += step) out.push(Math.round(v * 10) / 10);
    return out;
  }
  // The chart's title, wrapped to the width (about 7.8px a character at 14px bold), so a phone never clips it
  function titleLines(text, W) {
    const max = Math.floor(W / 7.8), lines = [];
    let line = "";
    for (const word of text.split(" ")) {
      if (line && (line + " " + word).length > max) { lines.push(line); line = word; } else line = line ? `${line} ${word}` : word;
    }
    lines.push(line);
    return { h: lines.length * 18, svg: lines.map((l, i) => `<text x="0" y="${16 + i * 18}" font-size="14" font-weight="700" fill="${C.ink}">${esc(l)}</text>`).join("") };
  }
  const trim = (name, W) => { const n = Math.floor((W - 10) / 7.4); return name.length > n ? name.slice(0, n - 1) + "…" : name; };
  const svgWrap = (W, H, alt, body) => `<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(alt)}" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="Figtree, system-ui, sans-serif" style="font-variant-numeric: tabular-nums"><style>text{paint-order:stroke;stroke:${C.card};stroke-width:3px;stroke-linejoin:round}</style><rect width="${W}" height="${H}" fill="${C.card}"/>${body}</svg>`;

  // Stat rows: label left, value right; the first ten and the highlighted row, or every row on Rank all
  function statRows(rows, o) {
    const list = sorted(rows, o.key, o.rankKey), n = list.length;
    let shown = o.all ? list : list.slice(0, 10);
    const hi = list.find((r) => r.id === o.hiId);
    if (hi && !shown.includes(hi)) shown = [...shown, hi];
    const e = cut.england;
    const item = (name, v, sub, cls = "") => `<li class="${cls}"><span class="lab">${esc(name)}<span class="sub">${sub}</span></span><span class="val">${v}</span></li>`;
    const val = (r) => (r[o.key] == null ? `<span class="few">${esc(r.gap ? "no fair figure" : "too few to report")}</span><span class="dagger">${r.gap ? DOUBLE : DAGGER}</span>` : esc(o.fv(r[o.key])) + (r[o.rankKey] ? "" : `<span class="dagger">${SECT}</span>`));
    const sub = (r) => esc(r.over52w != null && o.key === "over52wPct" ? `${fmt.n(r.over52w)} of ${fmt.n(r.total)} waits` : r.total != null ? `${fmt.n(r.total)} waits` : "") + (r[o.rankKey] ? ` · ${fmt.ordinal(r[o.rankKey])}` : "");
    return `<h2 class="vh">${o.all ? "Every" : "Top"} ${esc(o.group)}</h2><ol class="stat-rows">${item("England", esc(o.fv(e[o.key])), esc(o.key === "over52wPct" ? `${fmt.n(e.over52w)} of ${fmt.n(e.total)} waits` : `${fmt.n(e.total)} waits`), "england")}
      ${shown.map((r) => item(r.name, val(r), sub(r), r.id === o.hiId ? "selected" : "")).join("")}</ol>
      ${o.all || n <= 10 ? "" : `<p><button class="btn small ghost" type="button" data-see-all>See all ${n} ${esc(o.group)}</button></p>`}`;
  }

  // ---------------------------------------------------------------- the chart as a PNG (suppressed values stay words)
  function exportPng() {
    const svg = root.querySelector("#chart svg");
    const status = root.querySelector("#cite-status");
    if (!svg) { status.textContent = "Pick a chart view (not Rank all) to download it."; return; }
    const W = +svg.getAttribute("width"), H = +svg.getAttribute("height"), foot = 72, scale = 2;
    const img = new Image();
    const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)], { type: "image/svg+xml" }));
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = (W + 40) * scale; c.height = (H + foot + 40) * scale;
      const g = c.getContext("2d");
      g.scale(scale, scale);
      g.fillStyle = "#FBF8F2"; g.fillRect(0, 0, W + 40, H + foot + 40);
      g.drawImage(img, 20, 20, W, H);
      g.fillStyle = C.line; g.fillRect(20, H + 28, W, 1);
      g.fillStyle = C.ink3; g.font = "400 12px Figtree, system-ui, sans-serif"; g.textBaseline = "alphabetic";
      g.fillText(`Source: ${cut.source}, ${cut.monthLabel}.`, 20, H + 48);
      g.fillText(`${DAGGER} Fewer than five: suppressed, not zero.`, 20, H + 64);
      g.fillStyle = C.ink; g.font = "700 13px Figtree, system-ui, sans-serif"; g.textAlign = "right";
      g.fillText(`The Waiting Times - data to ${cut.monthLabel}`, W + 20, H + 88);
      URL.revokeObjectURL(url);
      c.toBlob((b) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(b);
        a.download = `the-waiting-times-${cut.specialty}-${current.s.measure}-${cut.month}.png`;
        document.body.appendChild(a); a.click(); a.remove();
        status.textContent = "Downloaded the chart.";
      });
    };
    img.src = url;
  }

  go(fromUrl(), { push: false });
})();
