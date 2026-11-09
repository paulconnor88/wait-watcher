// The explorer's sentence engine. Pure functions over three inputs: /data/index.json (every word), one cut file (one
// month's figures) and one series file (the same figures over time). Nothing here names a dataset, a treatment or a
// measure; nothing here computes a figure. It picks values out of the cut and puts them into the index's templates.
(function (root) {
  "use strict";

  // ---------------------------------------------------------------- templates
  // Every {slot} must be filled: a missing word is a bug to fix, never a blank in a sentence someone will cite
  function fill(template, data) {
    return template.replace(/\{(\w+)\}/g, (_, k) => {
      if (data[k] == null) throw new Error(`template slot {${k}} has no value: "${template}"`);
      return String(data[k]);
    });
  }

  const monthLabel = (ds, m) => (ds.months.find((x) => x.id === m) || {}).label ||
    (/^\d{4}-\d\d$/.test(m || "") ? new Date(`${m}-01T12:00:00Z`).toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" }) : "that month");
  const monthShort = (ds, m) => monthLabel(ds, m).replace(/^(\w{3})\w*/, "$1");

  // ---------------------------------------------------------------- the index
  function find(ix, sp) {
    for (const ds of ix.datasets) {
      const thing = (ds.things || []).find((t) => t.id === sp);
      if (thing) return { ds, thing };
    }
    return null;
  }
  const measureOf = (ds, id) => (ds.measures || []).find((m) => m.id === id);
  const geoOf = (ds, id) => (ds.geographies || []).find((g) => g.id === id);
  const areaOf = (ds, by, id) => { const g = geoOf(ds, by); return g && g.areas ? g.areas.find((a) => a.id === id) : null; };
  const areaName = (ds, by, id) => { const a = areaOf(ds, by, id); return a ? a.short || a.name : id; };

  // ---------------------------------------------------------------- state <-> URL
  // One state is one URL, in one parameter order. window only appears when it means something (a series).
  const ORDER = ["sp", "by", "measure", "window", "month", "hl", "view", "via"];

  function toQuery(st) {
    const p = [];
    for (const k of ORDER) {
      let v = st[k];
      if (k === "window" && st.measure !== "trend") continue;
      if (k === "view" && (v === "rank" || st.measure === "trend")) continue;   // the default, or implied by the measure
      if (v == null || v === "" || (k === "hl" && !v.length)) continue;
      p.push(`${k}=${k === "hl" ? v.map(encodeURIComponent).join(",") : encodeURIComponent(v)}`);
    }
    return "?" + p.join("&");
  }

  // Reads a query string into a state. Missing slots take the index's defaults; a slot that names something without a
  // checked cut is a problem, reported with what does exist, never silently swapped for something else.
  function fromQuery(ix, search) {
    const u = new URLSearchParams(search);
    const d = ix.defaults, problems = [];
    const st = { sp: u.get("sp") || d.sp, by: u.get("by") || d.by, measure: u.get("measure") || d.measure,
      window: u.get("window") || d.window, month: u.get("month"), view: u.get("view") || d.view,
      hl: (u.get("hl") || "").split(",").filter(Boolean), via: u.get("via") || null };
    const f = find(ix, st.sp);
    if (!f) { problems.push({ slot: "sp", text: "There's no checked data for that treatment." }); return { st, problems }; }
    const { ds, thing } = f;
    if (!st.month) st.month = thing.months[thing.months.length - 1] || ds.latest;
    if (!thing.months.length) problems.push({ slot: "sp", text: `${thing.label}: ${thing.disabled}.` });
    const m = measureOf(ds, st.measure);
    if (!m) problems.push({ slot: "measure", text: "That measure isn't in the checked data." });
    const g = geoOf(ds, st.by);
    if (!g || g.status !== "live") problems.push({ slot: "by", text: g ? `${g.label}: ${g.reason}.` : "That geography isn't in the checked data." });
    if (!thing.months.includes(st.month)) problems.push({ slot: "month", text: `No ${thing.name} figures for ${monthLabel(ds, st.month)}. Months that exist: ${monthLabel(ds, thing.months[0])} to ${monthLabel(ds, thing.months[thing.months.length - 1])}.` });
    if (m && m.kind === "series" && !m.windows.some((w) => w.id === st.window)) problems.push({ slot: "window", text: "That time window isn't one of the options." });
    if (m && m.kind === "series") st.view = "trend";
    else if (st.view === "trend") problems.push({ slot: "view", text: `"How has it changed?" shows ${(measureOf(ds, "trend") || {}).label || "the series"} over time: choose it from the first slot.` });
    if (!ix.views.some((v) => v.id === st.view)) problems.push({ slot: "view", text: "That view doesn't exist." });
    if (st.hl.length > ix.highlightMax) problems.push({ slot: "hl", text: `Highlight up to ${ix.highlightMax}.` });
    for (const id of st.hl) if (g && g.areas && !areaOf(ds, st.by, id)) problems.push({ slot: "hl", text: `${id} isn't one of the ${g.label}.` });
    return { st, problems };
  }

  // ---------------------------------------------------------------- time windows (counted back from the data month)
  function span(ix, st) {
    const { ds, thing } = find(ix, st.sp), m = measureOf(ds, "trend") || measureOf(ds, st.measure);
    const months = thing.months.filter((x) => x <= st.month);
    const end = months.length - 1;
    const options = (m && m.windows ? m.windows : []).map((w) => {
      const from = w.months ? Math.max(0, end - w.months + 1) : 0;
      const short = w.months && end + 1 < w.months;                  // the data doesn't go back that far from this month
      return { id: w.id, label: fill(w.label, { firstMonth: monthLabel(ds, months[0]) }), start: months[from], end: months[end],
        months: months.slice(from), note: w.note || null, short, disabled: end < 1 ? "A change needs two months." : null };
    });
    return { options, current: options.find((o) => o.id === st.window) || options[options.length - 1] };
  }

  // ---------------------------------------------------------------- the question: four slots, never reordered
  function question(ix, st) {
    const { ds, thing } = find(ix, st.sp), m = measureOf(ds, st.measure), g = geoOf(ds, st.by);
    const w = m.kind === "series" ? span(ix, st).current : null;
    const parts = {
      measure: m.kind === "series" ? `${m.label}, ${w.label}` : m.label,
      thing: thing.name, geo: g.label, month: monthLabel(ds, st.month),
    };
    const template = ds.question[m.kind === "series" ? "series" : "month"];
    // [{text}] and [{slot, text}] pieces, in the template's order, so the page can make each slot a button
    const out = [];
    let last = 0;
    template.replace(/\{(\w+)\}/g, (all, k, at) => {
      if (at > last) out.push({ text: template.slice(last, at) });
      out.push({ slot: { measure: "measure", thing: "sp", geo: "by", month: "month" }[k], text: parts[k] });
      last = at + all.length;
      return all;
    });
    if (last < template.length) out.push({ text: template.slice(last) });
    return out;
  }

  // ---------------------------------------------------------------- figures, as the cut has them
  function format(m, v, mode) {
    if (v == null) return null;
    const n = Number(v), s = Math.abs(n) >= 0.05 || n === 0 ? n.toFixed(m.dp) : String(n);   // the cut keeps tiny shares' own precision
    return fill(mode === "chart" ? m.chart : m.words, { v: s });
  }
  // A row's value for display: the figure, or why there isn't one (never a zero, never a number for a suppressed row)
  function shown(ix, m, row, mode) {
    if (!row) return null;
    if (row.gap) return { text: ix.gapText, mark: "‡", missing: true };
    if (row[m.field] == null) return { text: ix.suppressedText, mark: "†", missing: true };
    return { text: format(m, row[m.field], mode), mark: row[m.rankBy] ? "" : "§", missing: false };
  }

  const rowsFor = (ds, st, cut) => cut[geoOf(ds, st.by).rows] || [];
  const ranked = (m, rows) => rows.filter((r) => r[m.rankBy]).sort((a, b) => a[m.rankBy] - b[m.rankBy]);

  // ---------------------------------------------------------------- the caption under the chart
  function caption(ix, st, cut, series) {
    const { ds, thing } = find(ix, st.sp), m = measureOf(ds, st.measure), g = geoOf(ds, st.by);
    const month = monthLabel(ds, st.month), hl = st.hl[0] || null;
    const base = { waits: thing.waits, typical: thing.typical, name: thing.name, month, geos: g.label };

    if (m.kind === "series") {
      const of = measureOf(ds, m.of), w = span(ix, st).current;
      const at = (scope, mo) => { const i = series.months.indexOf(mo); const v = scope ? scope[i] : null; return v == null ? null : format(of, v, "words"); };
      const eng = series.england;
      const data = { ...base, startMonth: monthLabel(ds, w.start), eStart: at(eng, w.start), eEnd: at(eng, w.end) };
      const line = hl ? (series[st.by] || {})[hl] : null;
      if (hl && line) {
        const why = (mo) => ((series.flags[st.by] || {})[hl] || [])[series.months.indexOf(mo)];
        const words = (v, mo) => v ?? { gap: ix.gapText, none: ix.noneText }[why(mo)] ?? ix.suppressedText;
        return fill(m.caption.area, { ...data, area: areaName(ds, st.by, hl), start: words(at(line, w.start), w.start), end: words(at(line, w.end), w.end) });
      }
      return fill(m.caption.england, data);
    }

    const e = cut.england, rows = rowsFor(ds, st, cut);
    const data = { ...base, england: format(m, e[m.field], "words") };
    if (hl) {
      const r = rows.find((x) => x.id === hl), area = areaName(ds, st.by, hl);
      if (!r) return fill(ds.absentCaption, { ...data, area });
      if (r.gap) return fill(ds.gapCaption, { ...data, area });
      if (r[m.field] == null) return fill(ds.suppressedCaption, { ...data, area });
      return fill(m.caption.area, { ...data, area, value: format(m, r[m.field], "words"), oneIn: r.oneIn });
    }
    const rk = ranked(m, rows);
    if (rk.length < 2) return fill(m.caption.englandOnly, data);
    // "ranged from ... to ...": the lowest and highest of the ranked rows (enough waits to rank, a fair figure)
    return fill(m.caption.england, { ...data, min: format(m, rk[rk.length - 1][m.field], "words"), max: format(m, rk[0][m.field], "words") });
  }

  // The line under every chart: the data month and its publication date, from the index
  function sourceLine(ix, st) {
    const { ds } = find(ix, st.sp), mo = ds.months.find((x) => x.id === st.month);
    const d = new Date(`${mo.published}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
    return `Data to ${mo.label}, ${mo.revised ? "revised" : "published"} ${d}. ${ds.source.short}.`;
  }

  root.EXP = { fill, find, measureOf, geoOf, areaOf, areaName, toQuery, fromQuery, span, question, format, shown, rowsFor, ranked, caption, sourceLine, monthLabel, monthShort };
})(typeof window !== "undefined" ? window : globalThis);
