// /explore/: the explorer (deployed, unlinked: the site's front door is the holding page and the postcode lottery). A sentence with four slots, a chart that answers it, and a caption. Every state is a URL.
// Words come from /data/index.json through the sentence engine (explore-engine.js); figures come from cut files.
(async function () {
  "use strict";
  const root = document.getElementById("explorer");
  if (!root) return;
  const BASE = "/explore/";   // the explorer's address: every state is a URL here
  const $ = (id) => document.getElementById(id);
  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const C = { card: "#FBF8F2", ink: "#1F2A26", ink2: "#5F5E5A", line: "#D3D1C7", grey: "#C9C6BC", green: "#2F6B4F", clay: "#D85A30", clayInk: "#B04A26" };

  // ---------------------------------------------------------------- data
  const cache = {};
  const getJSON = (url) => (cache[url] ||= fetch(url).then((r) => { if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.json(); }));
  let ix;
  try { ix = await getJSON("/data/index.json"); } catch (e) { return fail("The data didn't load. Refresh to try again."); }
  const posts = (await getJSON("/data/posts.json").catch(() => ({ posts: [] }))).posts;
  const loadCut = (st) => { const { ds } = EXP.find(ix, st.sp); return getJSON(EXP.fill(ds.cutPath, { sp: st.sp, month: st.month })); };
  const loadSeries = (st) => { const { ds } = EXP.find(ix, st.sp); return getJSON(EXP.fill(ds.seriesPath, { sp: st.sp })); };

  // ---------------------------------------------------------------- events (through the event-log function; no identifiers)
  const arrival = (() => {
    // The post a visitor arrived from, for this browser session; a direct visitor never gets one
    const ok = (v) => (v && /^[a-z0-9][a-z0-9-]{0,60}$/.test(v) ? v : null);
    let via = null;
    try { via = ok(sessionStorage.getItem("twx.via")); } catch (e) {}
    const fromUrl = ok(new URLSearchParams(location.search).get("via"));
    if (!via && fromUrl) { via = fromUrl; try { sessionStorage.setItem("twx.via", via); } catch (e) {} }
    return { via, arrival: via ? "post" : "direct" };
  })();
  // Free text (a "can't find it" request, a pulse comment) loses anything that could identify someone before it's sent
  const scrub = (t) => String(t).replace(/[^\s@]+@[^\s@]+/g, "[removed]").replace(/\+?\d[\d\s-]{8,}\d/g, "[removed]")
    .replace(/\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b/gi, "[removed]");
  // ?me=1 leaves this browser out (the same localStorage flag as assets/track.js; nothing is sent); ?me=0 undoes it
  const quiet = (() => {
    const me = new URLSearchParams(location.search).get("me");
    try {
      if (me === "1") localStorage.setItem("twt.me", "1");
      else if (me === "0") localStorage.removeItem("twt.me");
      return localStorage.getItem("twt.me") === "1";
    } catch (e) { return false; }
  })();
  function emit(type, extra = {}) {
    if (quiet) return;
    for (const k of ["question", "comment"]) if (extra[k]) extra[k] = scrub(extra[k]);
    const ev = { type, page: "explore", view: BASE + EXP.toQuery({ ...st, via: null }), via: arrival.via, arrival: arrival.arrival, ts: new Date().toISOString(), ...extra };
    fetch("/.netlify/functions/event-log", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(ev), keepalive: true }).catch(() => {});
  }

  // ---------------------------------------------------------------- state
  let st, showAll = false, opener = null;
  let drawn = null;   // what the chart shows now: { view, items | trend, caption }, so the PNG is the chart on screen
  window.addEventListener("popstate", () => { load(location.search); });
  load(location.search);

  function load(search) {
    const r = EXP.fromQuery(ix, search);
    st = r.st;
    showAll = false;
    if (r.problems.length) return problem(r.problems);
    render();
  }
  // Change one slot: a new URL, then a render
  function set(patch, event) {
    st = { ...st, ...patch };
    const g = EXP.geoOf(EXP.find(ix, st.sp).ds, st.by);
    st.hl = st.hl.filter((id) => g.areas.some((a) => a.id === id));
    showAll = false;
    history.pushState(null, "", BASE + EXP.toQuery(st));
    if (event) emit(event.type, event.extra);
    render();
  }

  function problem(list) {
    $("q").textContent = "That view isn't in the checked data.";
    $("hlrow").innerHTML = "";
    $("chart").innerHTML = `<div class="empty"><ul class="plain">${list.map((p) => `<li>${esc(p.text)}</li>`).join("")}</ul>
      <p><a class="btn ghost" href="${BASE}">Start from the latest data</a></p></div>`;
    $("caption").textContent = ""; $("srcLine").textContent = ""; $("notes").innerHTML = "";
  }
  function fail(msg) { $("chart").innerHTML = `<div class="empty">${esc(msg)}</div>`; }

  // ---------------------------------------------------------------- render
  async function render() {
    const { ds, thing } = EXP.find(ix, st.sp), m = EXP.measureOf(ds, st.measure), g = EXP.geoOf(ds, st.by);
    renderQuestion();
    renderHighlights(ds, g);
    ["rank", "compare", "trend"].forEach((v) => $(`tab-${v}`).setAttribute("aria-pressed", String(st.view === v)));
    let cut, series = null;
    try {
      cut = await loadCut(st);
      if (m.kind === "series") series = await loadSeries(st);
    } catch (e) { return fail("That cut didn't load. Refresh to try again."); }
    drawn = { view: st.view, ds, m, g, series };
    if (st.view === "trend") renderTrend(ds, m, g, series);
    else if (st.view === "compare") renderCompare(ds, m, g, cut);
    else renderRank(ds, m, g, cut);
    drawn.caption = EXP.caption(ix, st, cut, series);
    $("caption").textContent = drawn.caption;
    $("srcLine").textContent = EXP.sourceLine(ix, st);
    $("foot-note").textContent = ds.footnote;
    renderPostLinks();
    if (refocus) { const b = root.querySelector(`[data-pick="${refocus}"]`); refocus = null; if (b) b.focus(); }
    document.title = `${EXP.question(ix, st).map((p) => p.text).join("")} | The Waiting Times`;
    void thing;
  }

  function renderQuestion() {
    $("q").innerHTML = EXP.question(ix, st).map((p) => (p.slot ? `<button type="button" class="pill" data-pick="${p.slot}" aria-haspopup="dialog">${esc(p.text)}<span class="vh"> (change)</span></button>` : esc(p.text))).join("");
  }

  function renderHighlights(ds, g) {
    const tags = st.hl.map((id) => `<button type="button" class="hl-tag" data-rm="${esc(id)}" aria-label="Remove ${esc(EXP.areaName(ds, st.by, id))}">${esc(EXP.areaName(ds, st.by, id))} <span aria-hidden="true">×</span></button>`).join("");
    $("hlrow").innerHTML = `<span>Highlight:</span>${tags}${st.hl.length < ix.highlightMax ? `<button type="button" class="hl-tag add" data-pick="area" aria-haspopup="dialog">+ Add ${esc(g.add)}</button>` : ""}`;
  }

  // A row's figure, as the cut has it, with its mark (†, ‡, §)
  const valueHtml = (m, row, mode = "chart") => {
    const s = EXP.shown(ix, m, row, mode);
    return s.missing ? `${esc(s.text)} <span class="dagger">${s.mark}</span>` : `${esc(s.text)}${s.mark ? ` <span class="dagger">${s.mark}</span>` : ""}`;
  };
  const marksUsed = { "†": false, "‡": false, "§": false };
  function notes(used) {
    const n = [];
    if (used["†"]) n.push(`<span class="dagger">†</span> ${esc(ix.suppressedNote)}`);
    if (used["‡"]) n.push(`<span class="dagger">‡</span> ${esc(EXP.fill(ix.gapNote, { gapLimitPct: ix.rules.gapLimitPct }))}`);
    if (used["§"]) n.push(`<span class="dagger">§</span> Fewer than ${ix.rules.rankMin} waits: shown, not ranked.`);
    $("notes").innerHTML = n.map((x) => `<p class="source">${x}</p>`).join("");
  }
  const markOf = (m, r) => EXP.shown(ix, m, r).mark;
  // One drawn row, in words and figures from the cut (never a number for a suppressed row)
  function item(ds, m, r, e) {
    if (r.england) return { name: "England", text: EXP.format(m, e[m.field], "chart"), v: e[m.field], kind: "eng", mark: "" };
    if (r.absent) return { name: EXP.areaName(ds, st.by, r.id), text: ix.noneText, v: null, kind: "hl", mark: "" };
    const sh = EXP.shown(ix, m, r);
    return { name: EXP.areaName(ds, st.by, r.id), text: sh.text, v: sh.missing ? null : r[m.field], kind: st.hl.includes(r.id) ? "hl" : "row", mark: sh.mark };
  }

  // ---------------------------------------------------------------- view 1: where is it highest?
  function renderRank(ds, m, g, cut) {
    const rows = EXP.rowsFor(ds, st, cut), e = cut.england;
    const ranked = EXP.ranked(m, rows);
    const unranked = rows.filter((r) => !r[m.rankBy] && r[m.field] != null).sort((a, b) => b[m.field] - a[m.field]);
    const missing = rows.filter((r) => r[m.field] == null).sort((a, b) => a.name.localeCompare(b.name));
    let list = [...ranked];
    const at = list.findIndex((r) => r[m.field] < e[m.field]);
    list.splice(at < 0 ? list.length : at, 0, { england: true });
    list = [...list, ...unranked, ...missing];
    const max = Math.max(e[m.field] || 0, ...rows.map((r) => r[m.field] || 0)) || 1;
    const N = 8;
    const shown = showAll ? list : list.filter((r, i) => i < N || r.england || st.hl.includes(r.id));
    const used = { ...marksUsed };
    drawn.items = shown.map((r) => item(ds, m, r, e));
    const width = (v) => (v == null ? 0 : Math.max(1.5, (v / max) * 100));
    const items = shown.map((r) => {
      if (r.england) return `<li class="row eng"><div class="top"><span>England</span><span>${esc(EXP.format(m, e[m.field], "chart"))}</span></div><div class="track"><div class="bar" style="width:${width(e[m.field])}%"></div></div></li>`;
      const on = st.hl.includes(r.id), mk = markOf(m, r);
      if (mk) used[mk] = true;
      return `<li><button type="button" class="row${r[m.field] == null ? " sup" : ""}" aria-pressed="${on}" data-area="${esc(r.id)}"><span class="top"><span>${esc(EXP.areaName(ds, st.by, r.id))}</span><span>${valueHtml(m, r)}</span></span><span class="track"><span class="bar" style="width:${width(r[m.field])}%"></span></span></button></li>`;
    }).join("");
    const total = rows.length;
    $("chart").innerHTML = `<p class="vh">${esc(m.label)}, ${esc(g.label)}, highest first. Select one to highlight it.</p><ol class="bars">${items}</ol>
      ${total > N ? `<button type="button" class="more" id="more">${showAll ? "Show fewer" : `Show all ${total} ${esc(g.label)}`}</button>` : ""}`;
    notes(used);
    const more = $("more");
    if (more) more.onclick = () => { showAll = !showAll; emit("show-all", { on: showAll }); render(); };
  }

  // ---------------------------------------------------------------- view 2: how does mine compare?
  function renderCompare(ds, m, g, cut) {
    if (!st.hl.length) {
      $("chart").innerHTML = `<div class="empty"><p>Add ${esc(g.add)} to see it next to England.</p><button type="button" class="btn ghost" data-pick="area" aria-haspopup="dialog">+ Add ${esc(g.add)}</button></div>`;
      return notes({});
    }
    const rows = EXP.rowsFor(ds, st, cut), e = cut.england, used = { ...marksUsed };
    const picked = st.hl.map((id) => rows.find((r) => r.id === id) || { id, absent: true });
    const list = [...picked, { england: true }].sort((a, b) => (b.england ? e[m.field] : b[m.field] ?? -1) - (a.england ? e[m.field] : a[m.field] ?? -1));
    const max = Math.max(e[m.field], ...picked.map((r) => r[m.field] || 0)) || 1;
    drawn.items = list.map((r) => item(ds, m, r, e));
    const width = (v) => (v == null ? 0 : Math.max(1.5, (v / max) * 100));
    const diff = (r) => {
      const d = r[m.field + "VsEngland"];
      if (d == null) return "";
      return `<span class="diff">${d === 0 ? "Level with England" : `${Math.abs(d).toFixed(m.dp)} ${esc(m.diffUnit)} ${d > 0 ? "above" : "below"} England`}</span>`;
    };
    $("chart").innerHTML = `<ol class="bars cmp">${list.map((r) => {
      if (r.england) return `<li class="row cmpbar eng"><div class="top"><span>England</span><span>${esc(EXP.format(m, e[m.field], "chart"))}</span></div><div class="track"><div class="bar" style="width:${width(e[m.field])}%"></div></div></li>`;
      const name = EXP.areaName(ds, st.by, r.id);
      if (r.absent) return `<li class="row cmpbar hl"><div class="top"><span>${esc(name)}</span><span>${esc(ix.noneText)}</span></div><span class="diff">No ${esc(EXP.find(ix, st.sp).thing.waits)} in this month's figures.</span></li>`;
      const mk = markOf(m, r); if (mk) used[mk] = true;
      return `<li class="row cmpbar hl"><div class="top"><span>${esc(name)}</span><span>${valueHtml(m, r)}</span></div><div class="track"><div class="bar" style="width:${width(r[m.field])}%"></div></div>${diff(r)}</li>`;
    }).join("")}</ol>`;
    notes(used);
  }

  // ---------------------------------------------------------------- view 3: how has it changed? (inline SVG)
  function renderTrend(ds, m, g, series) {
    const { svg, used } = trendSVG(ds, m, g, series, Math.max(300, Math.min($("chart").clientWidth || 640, 680)));
    drawn.used = used;
    $("chart").innerHTML = svg;
    notes(used);
  }

  function trendSVG(ds, m, g, series, W) {
    const w = EXP.span(ix, st).current, months = w.months;
    const idx = months.map((mo) => series.months.indexOf(mo));
    const pick = (line) => idx.map((i) => (line ? line[i] : null));
    const eng = pick(series.england);
    const others = Object.entries(series[st.by] || {}).filter(([id]) => !st.hl.includes(id));
    const hls = st.hl.map((id) => ({ id, p: pick((series[st.by] || {})[id]) }));
    const vals = [...eng, ...others.flatMap(([, l]) => pick(l)), ...hls.flatMap((h) => h.p)].filter((v) => v != null);
    const mx = Math.max(...vals) * 1.08 || 1;
    const H = 300, L = 40, R = Math.min(170, Math.max(96, W * 0.3)), T = 14, B = 34;
    const x = (i) => L + (W - L - R) * i / Math.max(1, months.length - 1), y = (v) => T + (H - T - B) * (1 - v / mx);
    const path = (p) => { let d = "", pen = false; p.forEach((v, i) => { if (v == null) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`; pen = true; }); return d; };
    const step = [0.5, 1, 2, 5, 10].find((s) => mx / s <= 6) || 20;
    let s = "";
    for (let v = 0; v < mx; v += step) s += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="${C.line}"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" fill="${C.ink2}">${esc(EXP.fill(m.chart, { v: +v.toFixed(1) }))}</text>`;
    const lab = (i) => EXP.monthShort(ds, months[i]);
    const last = months.length - 1, mid = Math.floor(last / 2);
    s += `<text x="${x(0)}" y="${H - 12}" fill="${C.ink2}">${esc(lab(0))}</text>`;
    if (mid > 0 && mid < last) s += `<text x="${x(mid)}" y="${H - 12}" text-anchor="middle" fill="${C.ink2}">${esc(lab(mid))}</text>`;
    if (last > 0) s += `<text x="${x(last)}" y="${H - 12}" text-anchor="end" fill="${C.ink2}">${esc(lab(last))}</text>`;
    others.forEach(([, l]) => { const d = path(pick(l)); if (d) s += `<path d="${d}" fill="none" stroke="${C.grey}" stroke-width="1" opacity=".55"/>`; });
    const labels = [];
    s += `<path d="${path(eng)}" fill="none" stroke="${C.green}" stroke-width="3" stroke-linejoin="round"/>`;
    if (eng[last] != null) labels.push({ v: eng[last], name: "England", fig: EXP.format(m, eng[last], "chart"), c: C.green });
    const dash = ["", "6 4", "2 4"], used = { ...marksUsed };
    hls.forEach((h, i) => {
      const d = path(h.p);
      if (d) s += `<path d="${d}" fill="none" stroke="${C.clay}" stroke-width="3" stroke-dasharray="${dash[i]}" stroke-linejoin="round"/>`;
      const name = EXP.areaName(ds, st.by, h.id);
      const end = h.p[last];
      if (end != null) labels.push({ v: end, name, fig: EXP.format(m, end, "chart"), c: C.clayInk });
      else {
        const why = ((series.flags[st.by] || {})[h.id] || [])[idx[last]];
        const mark = why === "gap" ? "‡" : why === "none" ? "" : "†";
        if (mark) used[mark] = true;
        labels.push({ v: 0, name, fig: `${why === "gap" ? ix.gapText : why === "none" ? ix.noneText : ix.suppressedText}${mark}`, c: C.clayInk });
      }
    });
    // End labels: name on one line, figure on the next, cut to the space on the right (about 6.6px a character)
    const fit = Math.max(8, Math.floor((R - 8) / 6.6));
    labels.sort((a, b) => b.v - a.v);
    let prev = -99;
    labels.forEach((l) => {
      // a long figure ("too few to report†") wraps at spaces too
      const figs = [];
      for (const word of l.fig.split(" ")) { const lastLine = figs[figs.length - 1]; if (lastLine && (lastLine + " " + word).length <= fit) figs[figs.length - 1] = lastLine + " " + word; else figs.push(word); }
      let yy = y(l.v) - 2; if (yy - prev < 16 + 14 * figs.length) yy = prev + 16 + 14 * figs.length - 14; prev = yy + 14 * (figs.length - 1);
      const name = l.name.length > fit ? l.name.slice(0, fit - 1) + "…" : l.name;
      s += `<text x="${W - R + 6}" y="${yy}" fill="${l.c}" font-weight="700">${esc(name)}${figs.map((f) => `<tspan x="${W - R + 6}" dy="14">${esc(f)}</tspan>`).join("")}</text>`;
    });
    const alt = EXP.caption(ix, st, null, series);
    return { svg: `<svg class="chart" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(alt)}"><g font-family="Figtree, system-ui, sans-serif" font-size="12">${s}</g></svg>`, used };
  }

  // ---------------------------------------------------------------- posts: the banner, the back-links
  // A post's chart is the same chart when everything but the highlights matches (they're the reader's own to change)
  const sameChart = (c) => ["sp", "by", "measure", "month", "view"].every((k) => (c[k] ?? null) === (st[k] ?? null)) &&
    (st.measure !== "trend" || c.window === st.window);
  const fromPost = posts.find((p) => p.charts.length && p.platforms.some((pl) => pl.via === arrival.via));
  let bannerOpen = !!fromPost;
  try { if (sessionStorage.getItem("twx.banner") === "closed") bannerOpen = false; } catch (e) {}
  const nWord = (n) => ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"][n] || String(n);

  function renderPostLinks() {
    const b = $("from");
    b.hidden = !bannerOpen;
    if (bannerOpen) {
      const i = fromPost.charts.findIndex((c) => sameChart(c.state));
      $("fromTitle").textContent = `From the post: ${fromPost.title}.`;
      $("fromLine").textContent = i >= 0 ? `This is chart ${i + 1} of ${fromPost.charts.length}, the exact cut behind it. Change anything you like.`
        : "You've gone beyond the post's charts. Tap one to go back.";
      $("readPost").href = fromPost.read;
      $("pcharts").innerHTML = fromPost.charts.map((c, j) => `<button type="button" class="pc" data-chart="${j}" aria-pressed="${j === i}">${j + 1}. ${esc(c.label)}</button>`).join("");
    }
    // Under the caption: the post this exact chart is in, or else one that wrote about this treatment
    let exact = null, topic = null;
    for (const p of posts) p.charts.forEach((c, j) => {
      if (!exact && sameChart(c.state)) exact = { p, j };
      else if (!topic && c.state.sp === st.sp && st.sp !== ix.defaults.sp) topic = p;
    });
    const w = $("writ"), { thing } = EXP.find(ix, st.sp);
    if (exact) w.innerHTML = `This chart appears in <a href="${esc(exact.p.read)}" data-post="${esc(exact.p.id)}" data-from="appears-in">${esc(exact.p.title)}</a>${exact.p.charts.length > 1 ? ` (chart ${exact.j + 1})` : ""}.`;
    else if (topic) w.innerHTML = `We've written about ${esc(thing.name)} in <a href="${esc(topic.read)}" data-post="${esc(topic.id)}" data-from="written-about">${esc(topic.title)}</a>.`;
    w.hidden = !exact && !topic;
  }
  $("pcharts").addEventListener("click", (e) => {
    const b = e.target.closest("[data-chart]");
    if (!b) return;
    const n = +b.dataset.chart, c = fromPost.charts[n];
    set({ ...c.state, hl: c.state.hl.slice(), via: st.via }, { type: "post-chart", extra: { post: fromPost.id, chart: n + 1 } });
  });
  $("fromX").onclick = () => { bannerOpen = false; try { sessionStorage.setItem("twx.banner", "closed"); } catch (e) {} $("from").hidden = true; $("q").querySelector("button")?.focus(); };
  $("readPost").addEventListener("click", () => emit("post-click", { post: fromPost.id, from: "banner" }));
  // Links to posts anywhere on the page (the back-link line and the Latest writing strip) say where they were clicked
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-post]");
    if (a) emit("post-click", { post: a.dataset.post, from: a.dataset.from });
  });

  // ---------------------------------------------------------------- highlights
  function toggle(id) {
    const { ds } = EXP.find(ix, st.sp);
    let hl = st.hl.slice();
    if (hl.includes(id)) hl = hl.filter((x) => x !== id);
    else {
      if (hl.length >= ix.highlightMax) toast(`${ix.highlightMax} at most. Swapped out ${EXP.areaName(ds, st.by, hl[0])}.`);
      if (hl.length >= ix.highlightMax) hl.shift();
      hl.push(id);
    }
    set({ hl }, { type: "highlight", extra: { area: id, on: hl.includes(id) } });
  }

  root.addEventListener("click", (e) => {
    const pick = e.target.closest("[data-pick]");
    if (pick) return openPicker(pick.dataset.pick, pick);
    const rm = e.target.closest("[data-rm]");
    if (rm) return toggle(rm.dataset.rm);
    const row = e.target.closest("[data-area]");
    if (row) return toggle(row.dataset.area);
    const tab = e.target.closest("[data-view]");
    if (tab) {
      const v = tab.dataset.view, { ds } = EXP.find(ix, st.sp), m = EXP.measureOf(ds, st.measure);
      if (v === st.view) return;
      const series = (ds.measures || []).find((x) => x.kind === "series");
      if (v === "trend") return set({ view: "trend", measure: series.id }, { type: "view-switch", extra: { to: v } });
      return set({ view: v, measure: m.kind === "series" ? m.of : st.measure }, { type: "view-switch", extra: { to: v } });
    }
  });

  // ---------------------------------------------------------------- pickers (bottom sheets)
  const sheet = $("sheet");
  // The sentence redraws after a choice, so focus goes back to the same slot's new button
  let refocus = null;
  sheet.addEventListener("close", () => { if (opener && document.contains(opener)) opener.focus(); });
  sheet.addEventListener("click", (e) => { if (e.target === sheet) sheet.close(); });
  $("sheetX").onclick = () => sheet.close();

  function opt(v, label, small, current, disabled) {
    return `<button type="button" class="opt" data-v="${esc(v)}"${current ? ' aria-current="true"' : ""}${disabled ? " disabled" : ""}>${esc(label)}${small ? `<small>${esc(small)}</small>` : ""}</button>`;
  }
  const heading = (t) => `<p class="optgroup">${esc(t)}</p>`;

  function openPicker(kind, from) {
    opener = from;
    const { ds, thing } = EXP.find(ix, st.sp), m = EXP.measureOf(ds, st.measure), g = EXP.geoOf(ds, st.by);
    let title = "", body = "", search = null, choose = null;
    if (kind === "measure") {
      title = "What do you want to know?";
      const months = ds.measures.filter((x) => x.kind === "month"), series = ds.measures.filter((x) => x.kind === "series");
      const sp = EXP.span(ix, st);
      body = heading("One month") + months.map((x) => opt(x.id, x.label, EXP.monthLabel(ds, st.month), st.measure === x.id)).join("") +
        series.map((x) => heading("Over time") + sp.options.map((o) => {
          const why = o.disabled || (o.short ? `The data starts in ${EXP.monthLabel(ds, ds.firstMonth)}, so there aren't ${o.label.replace(/^last /, "")} up to ${EXP.monthLabel(ds, st.month)}.` : null);
          return opt(`${x.id}:${o.id}`, `${x.label}, ${o.label}`, why || `${EXP.monthLabel(ds, o.start)} to ${EXP.monthLabel(ds, o.end)}${o.note ? `, ${o.note}` : ""}`, st.measure === x.id && st.window === o.id, !!why);
        }).join("")).join("");
      choose = (v) => {
        const [id, win] = v.split(":"), x = EXP.measureOf(ds, id);
        set(x.kind === "series" ? { measure: id, window: win, view: "trend" } : { measure: id, view: st.view === "trend" ? "rank" : st.view },
          { type: "control-change", extra: { control: "measure", value: v } });
      };
    }
    if (kind === "sp") {
      title = ds.thingPicker.title;
      search = ds.thingPicker.search;
      const list = (q) => {
        const n = (t) => t.toLowerCase();
        const hit = (t) => !q || [t.label, ...(t.synonyms || [])].some((s) => n(s).includes(n(q)));
        let html = "";
        for (const d of ix.datasets) {
          if (d.status === "live") {
            const items = d.things.filter(hit).map((t) => opt(t.id, t.label, t.disabled || (q && !n(t.label).includes(n(q)) ? `matches “${q}”` : null), t.id === st.sp, !t.months.length));
            if (items.length) html += heading(d.pickerHeading) + items.join("");
          }
        }
        const coming = ix.datasets.filter((d) => d.status !== "live" && (!q || [d.label, ...(d.synonyms || [])].some((s) => n(s).includes(n(q)))));
        if (coming.length) html += heading(coming[0].pickerHeading) + coming.map((d) => opt(d.id, d.label, d.note, false, true)).join("");
        return html || `<p class="source">No match for “${esc(q)}”.</p>`;
      };
      body = list("");
      search = { placeholder: ds.thingPicker.search, list };
      choose = (v) => set({ sp: v, month: EXP.find(ix, v).thing.months.includes(st.month) ? st.month : EXP.find(ix, v).thing.months.slice(-1)[0] }, { type: "control-change", extra: { control: "sp", value: v } });
    }
    if (kind === "by") {
      title = "Compare across";
      body = ds.geographies.map((x) => opt(x.id, x.label[0].toUpperCase() + x.label.slice(1), x.status === "live" ? x.about : x.reason, st.by === x.id, x.status !== "live")).join("");
      choose = (v) => set({ by: v, hl: [] }, { type: "control-change", extra: { control: "by", value: v } });
    }
    if (kind === "month") {
      title = "Data month";
      const ms = thing.months.slice().reverse();
      body = ms.map((id, i) => {
        const mo = ds.months.find((x) => x.id === id);
        const date = new Date(`${mo.published}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
        const tooEarly = m.kind === "series" && id === thing.months[0];
        return opt(id, mo.label, tooEarly ? "A change needs two months" : `${i === 0 ? "Latest available, published" : mo.revised ? "Revised" : "Published"} ${date}`, st.month === id, tooEarly);
      }).join("") + `<p class="source">${esc(ds.lag)}</p>`;
      choose = (v) => set({ month: v }, { type: "control-change", extra: { control: "month", value: v } });
    }
    if (kind === "area") {
      title = `Highlight which ${g.one}?`;
      const list = async (q) => {
        const cut = await loadCut(st), rows = EXP.rowsFor(ds, st, cut);
        const n = (t) => t.toLowerCase();
        const items = g.areas.filter((a) => !st.hl.includes(a.id) && (!q || n(`${a.name} ${a.short || ""} ${a.full || ""}`).includes(n(q)))).map((a) => {
          const r = rows.find((x) => x.id === a.id);
          const note = !r ? `No ${thing.waits} this month` : r.gap ? ix.gapText : r[m.field] == null ? ix.suppressedText : null;
          return opt(a.id, a.short || a.name, note, false, false);
        });
        return items.join("") || `<p class="source">No match for “${esc(q)}”.</p>`;
      };
      body = "";
      search = { placeholder: "Start typing a name", list };
      choose = (v) => toggle(v);
    }
    $("sheetH").textContent = title;
    $("sheetBody").innerHTML = (search ? `<label class="vh" for="find">Search</label><input id="find" type="search" placeholder="${esc(search.placeholder)}" autocomplete="off">` : "") +
      `<div id="opts">${body}</div><div class="missbox" id="missbox"><button type="button" class="linkish" id="missBtn">${esc(ix.missPrompt)}</button></div>`;
    const bind = () => $("opts").querySelectorAll(".opt[data-v]:not([disabled])").forEach((b) => (b.onclick = () => { refocus = opener && opener.dataset ? opener.dataset.pick : null; choose(b.dataset.v); sheet.close(); }));
    if (search) {
      const fill = async () => { $("opts").innerHTML = await search.list($("find").value.trim()); bind(); };
      $("find").oninput = fill;
      fill();
    } else bind();
    $("missBtn").onclick = () => {
      $("missbox").innerHTML = `<label for="missIn" class="f">What were you looking for?</label><input id="missIn" type="text" placeholder="Children’s waits in Kent"><button type="button" class="btn" id="missSend">Send</button><p class="source" id="missErr" role="alert"></p>`;
      $("missIn").focus();
      $("missSend").onclick = () => {
        const v = $("missIn").value.trim();
        if (!v) { $("missErr").textContent = "Tell us what you were looking for first."; return $("missIn").focus(); }
        emit("miss", { question: v.slice(0, 300), picker: kind });
        $("missbox").innerHTML = `<p class="source">Thanks. Questions like this decide what gets added next.</p>`;
      };
    };
    sheet.showModal();
    const first = search ? $("find") : $("opts").querySelector('.opt[aria-current="true"]') || $("opts").querySelector(".opt:not([disabled])");
    if (first) first.focus();
    emit("picker-open", { picker: kind });
  }

  let tt;
  function toast(msg) { const t = $("toast"); t.textContent = msg; t.classList.add("on"); clearTimeout(tt); tt = setTimeout(() => t.classList.remove("on"), 2400); }

  // ---------------------------------------------------------------- take-away: the sentence, the link, the chart
  // Copied links carry no via tag: whoever opens one didn't arrive from the post
  const shareUrl = () => location.origin + BASE + EXP.toQuery({ ...st, via: null });
  let tookAway = false;
  function afterTake(action) {
    emit("take-away", { action });
    if (!tookAway) { tookAway = true; $("after").hidden = false; }
  }
  function copy(text, done) {
    const fallback = () => {
      $("sheetH").textContent = "Copy this";
      $("sheetBody").innerHTML = `<label class="vh" for="copyText">Text to copy</label><textarea id="copyText" class="copybox" readonly>${esc(text)}</textarea><p class="source">Your browser didn't let the page copy it. Select it and copy.</p>`;
      opener = document.activeElement;
      sheet.showModal();
      $("copyText").select();
    };
    try { navigator.clipboard.writeText(text).then(() => toast(done), fallback); } catch (e) { fallback(); }
  }
  $("cp").onclick = () => {
    const { ds } = EXP.find(ix, st.sp);
    copy(`${drawn.caption} - The Waiting Times, from ${ds.source.copy}. ${shareUrl()} (data to ${EXP.monthLabel(ds, st.month)})`, "Sentence and source copied");
    afterTake("copy-sentence");
  };
  $("lk").onclick = () => { copy(shareUrl(), "Link copied"); afterTake("copy-link"); };
  $("dl").onclick = () => { downloadPng(); afterTake("download-png"); };

  // The chart as a 1080-wide PNG: question, chart, caption, source, data month, wordmark. Drawn from the same rows as
  // the page, so a suppressed value is "too few to report †" here too.
  function exportSvg() {
    const W = 1080, pad = 60, { ds, m, g } = drawn;
    const wrap = (t, n) => { const out = []; let l = ""; for (const w of t.split(" ")) { if ((l + " " + w).trim().length > n) { out.push(l.trim()); l = w; } else l += " " + w; } out.push(l.trim()); return out; };
    let y = 90, body = "";
    const used = { "†": false, "‡": false, "§": false };
    wrap(EXP.question(ix, st).map((x) => x.text).join(""), 40).forEach((l) => { body += `<text x="${pad}" y="${y}" font-size="40" font-weight="700" fill="${C.ink}">${esc(l)}</text>`; y += 50; });
    y += 24;
    if (drawn.view === "trend") {
      const t = trendSVG(ds, m, g, drawn.series, 640), sc = (W - 2 * pad) / 640;
      Object.keys(used).forEach((k) => { if (t.used[k]) used[k] = true; });
      body += `<g transform="translate(${pad},${y}) scale(${sc})">${t.svg.replace(/^<svg[^>]*>|<\/svg>$/g, "")}</g>`;
      y += 300 * sc + 30;
    } else {
      const rows = drawn.items.length ? drawn.items : [];
      const mx = Math.max(...rows.map((r) => r.v || 0)) || 1;
      rows.forEach((r) => {
        if (r.mark) used[r.mark] = true;
        const c = r.kind === "eng" ? C.green : r.kind === "hl" ? C.clay : C.ink, tc = r.kind === "eng" ? C.green : r.kind === "hl" ? C.clayInk : C.ink;
        const bold = r.kind !== "row" ? 700 : 400, name = r.name.length > 44 ? r.name.slice(0, 43) + "…" : r.name;
        body += `<text x="${pad}" y="${y}" font-size="24" fill="${tc}" font-weight="${bold}">${esc(name)}</text>` +
          `<text x="${W - pad}" y="${y}" font-size="24" text-anchor="end" fill="${r.v == null ? C.ink2 : tc}" font-weight="${r.v == null ? 400 : 700}">${esc(r.text)}${r.mark ? " " + r.mark : ""}</text>`;
        if (r.v != null) body += `<rect x="${pad}" y="${y + 10}" width="${Math.max(3, (W - 2 * pad) * r.v / mx).toFixed(1)}" height="16" rx="3" fill="${c}"/>`;
        y += 64;
      });
      if (!rows.length) { body += `<text x="${pad}" y="${y}" font-size="24" fill="${C.ink2}">Add ${esc(g.add)} to compare it with England.</text>`; y += 64; }
    }
    y += 10;
    wrap(drawn.caption, 62).forEach((l) => { body += `<text x="${pad}" y="${y}" font-size="26" fill="${C.ink}">${esc(l)}</text>`; y += 36; });
    const notes = [];
    if (used["†"]) notes.push(`† ${ix.suppressedNote}`);
    if (used["‡"]) notes.push(`‡ ${EXP.fill(ix.gapNote, { gapLimitPct: ix.rules.gapLimitPct })}`);
    if (used["§"]) notes.push(`§ Fewer than ${ix.rules.rankMin} waits: shown, not ranked.`);
    if (notes.length) { y += 10; notes.forEach((n) => wrap(n, 86).forEach((l) => { body += `<text x="${pad}" y="${y}" font-size="18" fill="${C.ink2}">${esc(l)}</text>`; y += 26; })); }
    y += 24;
    body += `<line x1="${pad}" x2="${W - pad}" y1="${y}" y2="${y}" stroke="${C.line}" stroke-width="2"/>`;
    y += 40;
    wrap(EXP.sourceLine(ix, st), 60).forEach((l, i, all) => {
      body += `<text x="${pad}" y="${y}" font-size="20" fill="${C.ink2}">${esc(l)}</text>`;
      if (i === all.length - 1) body += `<text x="${W - pad}" y="${y}" font-size="26" font-weight="700" text-anchor="end" fill="${C.ink}">The Waiting Times<tspan fill="${C.clay}">.</tspan></text>`;
      y += 28;
    });
    y += 30;
    return { svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${y}" viewBox="0 0 ${W} ${y}" font-family="Figtree, Helvetica, Arial, sans-serif"><rect width="100%" height="100%" fill="#F7F1E6"/>${body}</svg>`, W, H: y };
  }
  function downloadPng() {
    const { svg, W, H } = exportSvg(), img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = W; c.height = H;
      c.getContext("2d").drawImage(img, 0, 0);
      c.toBlob((b) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(b);
        a.download = `the-waiting-times-${st.sp}-${st.measure === "trend" ? `trend-${st.window}` : st.measure}-${st.month}.png`;
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
        toast("Chart downloaded");
      }, "image/png");
    };
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }

  // ---------------------------------------------------------------- does this look right?
  function bindPulse() {
    $("pulse").querySelectorAll("[data-pl]").forEach((b) => (b.onclick = () => {
      const v = b.dataset.pl;
      if (v !== "off") { emit("pulse", { expected: v }); $("pulse").innerHTML = `<span role="status">Thanks, that helps.</span>`; return; }
      $("pulse").innerHTML = `<label for="offIn" class="f">What looks wrong? We check every report against the NHS England file.</label>
        <textarea id="offIn" placeholder="The Essex figure looks high next to last month"></textarea><p class="source err" id="offErr" role="alert"></p>
        <button type="button" class="btn" id="offSend">Send report</button>`;
      $("offIn").focus();
      $("offIn").oninput = () => { $("offErr").textContent = ""; };
      $("offSend").onclick = () => {
        const t = $("offIn").value.trim();
        if (!t) { $("offErr").textContent = "Tell us what looks wrong first."; return $("offIn").focus(); }
        emit("pulse", { expected: "off", comment: t.slice(0, 1000) });
        $("pulse").innerHTML = `<span role="status">Thanks. We'll check it and correct it publicly if it's wrong.</span>`;
      };
    }));
  }
  bindPulse();

  // ---------------------------------------------------------------- after a take-away: what's it for? then one ask
  let purposeDone = false;
  $("purpose").querySelectorAll("[data-p]").forEach((b) => (b.onclick = () => {
    if (purposeDone) return;
    purposeDone = true;
    emit("purpose", { purpose: b.dataset.p });
    $("afterH").textContent = "Thanks, that helps.";
    $("afterP").textContent = "We only use this to learn who the tool is for.";
    $("purpose").querySelectorAll("[data-p]").forEach((x) => { x.setAttribute("aria-pressed", String(x === b)); x.disabled = x !== b; });
    // Only people writing news or doing NHS work get the 15-minute ask; everyone else gets Substack
    if (b.dataset.talk === "yes") { $("talk").hidden = false; $("talkEmail").focus(); } else $("sub").hidden = false;
  }));
  $("talkEmail").oninput = () => { $("talkErr").textContent = ""; };
  $("talkBtn").onclick = async () => {
    const v = $("talkEmail").value.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) { $("talkErr").textContent = "Enter an email address, like you@newsroom.co.uk"; return $("talkEmail").focus(); }
    $("talkBtn").disabled = true;
    // The email goes to the talk form and nowhere else: never into an event
    const purpose = $("purpose").querySelector('[aria-pressed="true"]')?.dataset.p || "";
    try {
      const r = await fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ "form-name": "talk", email: v, purpose, "bot-field": $("talkBot").value }).toString() });
      if (!r.ok) throw new Error(r.status);
      $("talk").innerHTML = `<h2>Thanks, we'll be in touch</h2><p>One email to set up a call. Nothing else.</p>`;
    } catch (e) { $("talkBtn").disabled = false; $("talkErr").textContent = "That didn't send. Try again?"; }
  };
  $("talkNo").onclick = () => { $("talk").hidden = true; $("sub").hidden = false; emit("talk-declined"); $("subBtn").focus(); };
  $("subBtn").addEventListener("click", () => emit("substack-click"));

  // ---------------------------------------------------------------- leave us feedback (its own form, not an event)
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-feedback]");
    if (!b) return;
    opener = b;
    $("sheetH").textContent = "Leave us feedback";
    $("sheetBody").innerHTML = `<p class="source">What's useful, what's missing, what's wrong. We read every one.</p>
      <label for="fbMsg" class="f">Your feedback</label><textarea id="fbMsg" class="fb"></textarea>
      <label for="fbEmail" class="f">Email, if you'd like a reply (optional)</label><input id="fbEmail" type="email" autocomplete="email">
      <p class="hp"><label>Leave this empty <input id="fbBot" tabindex="-1" autocomplete="off"></label></p>
      <p class="source err" id="fbErr" role="alert"></p><button type="button" class="btn" id="fbSend">Send feedback</button>`;
    sheet.showModal();
    $("fbMsg").focus();
    $("fbSend").onclick = async () => {
      const msg = $("fbMsg").value.trim(), mail = $("fbEmail").value.trim();
      if (!msg) { $("fbErr").textContent = "Write something first."; return $("fbMsg").focus(); }
      if (mail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail)) { $("fbErr").textContent = "That email doesn't look right. Leave it empty if you don't want a reply."; return $("fbEmail").focus(); }
      $("fbSend").disabled = true;
      try {
        const r = await fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ "form-name": "feedback", message: scrub(msg).slice(0, 2000), email: mail, view: BASE + EXP.toQuery({ ...st, via: null }), "bot-field": $("fbBot").value }).toString() });
        if (!r.ok) throw new Error(r.status);
        $("sheetBody").innerHTML = `<p role="status">Thanks. ${mail ? "We'll reply to that address, and use it for nothing else." : "We read every one."}</p>`;
      } catch (x) { $("fbSend").disabled = false; $("fbErr").textContent = "That didn't send. Try again?"; }
    };
  });

  emit("view-ping");
})();
