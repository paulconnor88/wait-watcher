// Explore your area: a ranked table and a map for one department, from the theme's data file (built from facts.json).
// The same rules as the findings page: too few to report, England pinned, neighbours, the few-people-treated note.
(async function () {
  const root = document.getElementById("explore");
  if (!root) return;
  const D = await fetch(root.dataset.src).then((r) => r.json());
  const MEASURES = {
    a_now:  { label: "Waits under 18 weeks", short: "Under 18 weeks, Aug 2026", unit: "%", better: "high", dp: 1, when: "August 2026" },
    a_then: { label: "Waits under 18 weeks a year earlier", short: "Under 18 weeks, Aug 2025", unit: "%", better: "high", dp: 1, when: "August 2025" },
    b_now:  { label: "Typical wait for people treated", short: "Typical wait, people treated, Jun to Aug 2026", unit: " weeks", better: "low", dp: 0, when: "June to August 2026" },
    c_now:  { label: "Waits over a year", short: "Over a year, Aug 2026", unit: "%", better: "low", dp: 1, when: "August 2026" },
  };
  const COLS = ["a_now", "a_then", "b_now", "c_now"];
  const $ = (s) => root.querySelector(s);
  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const SHORT = { "Leicester, Leicestershire and Rutland": "Leicestershire", "Bristol, North Somerset and South Gloucestershire": "Bristol",
    "Bath and North East Somerset, Swindon and Wiltshire": "Bath and Wiltshire", "Staffordshire and Stoke-on-Trent": "Staffordshire",
    "Herefordshire and Worcestershire": "Herefordshire and Worcs", "Cornwall and the Isles of Scilly": "Cornwall",
    "Shropshire, Telford and Wrekin": "Shropshire", "North East and North Cumbria": "North East", "Lancashire and South Cumbria": "Lancashire",
    "Nottingham and Nottinghamshire": "Nottinghamshire", "Derby and Derbyshire": "Derbyshire", "Humber and North Yorkshire": "Humber and N Yorks",
    "Coventry and Warwickshire": "Coventry", "Hampshire and Isle of Wight": "Hampshire", "Birmingham and Solihull": "Birmingham" };
  const short = (a) => SHORT[a] || a;
  const fmt = (v, m) => v == null ? null : (m.unit === "%" && v > 0 && v < 0.05) ? "under 0.1%" : (m.dp ? Number(v).toFixed(m.dp) : String(Math.round(v))) + m.unit;

  const deptCodes = Object.keys(D.departments).sort((a, b) => D.departments[a].plain.localeCompare(D.departments[b].plain));
  $("#dept").innerHTML = deptCodes.map((c) => `<option value="${c}">${esc(D.departments[c].plain)}</option>`).join("");
  $("#area").innerHTML = `<option value="">Choose an area</option>` + D.areas.map((a) => `<option value="${esc(a)}">${esc(a)}</option>`).join("");
  $("#dept").value = root.dataset.dept || deptCodes[0];
  let measure = "a_now";
  ["#dept", "#area"].forEach((s) => $(s).addEventListener("change", render));
  root.querySelectorAll(".seg button").forEach((b) => b.addEventListener("click", () => { measure = b.dataset.m; render(); }));

  const neighboursOf = (a) => new Set(D.neighbours.filter((p) => p.includes(a)).map((p) => (p[0] === a ? p[1] : p[0])));
  const low = (dept) => (D.low_treatment[dept] || { areas: {} }).areas;

  function render() {
    const dept = $("#dept").value, area = $("#area").value, m = measure, meas = MEASURES[m];
    const name = D.departments[dept].plain, nb = area ? neighboursOf(area) : new Set(), lt = low(dept);
    const v = D.values[m][dept] || {};
    const have = D.areas.filter((a) => v[a] != null).sort((x, y) => meas.better === "high" ? v[y] - v[x] : v[x] - v[y]);
    const few = D.areas.filter((a) => v[a] == null).sort();
    root.querySelectorAll(".seg button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.m === m)));

    const notes = [];
    const lowNames = Object.keys(lt).filter((a) => D.values.b_now[dept]?.[a] != null);
    if (lowNames.length) notes.push(`<p class="note"><strong>Few people treated.</strong> ${lowNames.map(esc).join("; ")} treated fewer than half as many people with an operation or procedure, for the size of ${lowNames.length > 1 ? "their" : "its"} waiting list, as the middle area for ${esc(name.toLowerCase())}. ${lowNames.length > 1 ? "Their" : "Its"} typical wait (marked <span class="dagger">†</span>) says as much about who was treated as about how long the list is.</p>`);
    if (area) notes.push(`<p class="note neutral"><strong>${esc(area)}</strong> is highlighted, with the ${nb.size} areas next door: ${[...nb].sort().map(esc).join("; ")}.</p>`);
    $("#notes").innerHTML = notes.join("");

    const cell = (a, c) => {
      const x = D.values[c][dept]?.[a];
      if (x == null) return `<td class="num few">too few to report</td>`;
      return `<td class="num">${esc(fmt(x, MEASURES[c]))}${c === "b_now" && lt[a] != null ? ` <span class="dagger" title="Few people treated">†</span>` : ""}</td>`;
    };
    const row = (a, i) => `<tr class="${a === area ? "selected" : ""}"><td class="rank">${i ?? "–"}</td><td>${esc(a)}${nb.has(a) ? `<span class="tag">next door</span>` : ""}</td>${COLS.map((c) => cell(a, c)).join("")}</tr>`;
    const e = D.england[dept];
    $("#table").innerHTML = `<caption class="vh">${esc(name)}: every local NHS area, ranked by ${esc(meas.label.toLowerCase())}</caption>
      <thead><tr><th scope="col">#</th><th scope="col">Area</th>${COLS.map((c) => `<th scope="col" class="num"><button data-m="${c === "a_then" ? "a_now" : c}" aria-pressed="${c === m}">${esc(MEASURES[c].short)}</button></th>`).join("")}</tr></thead>
      <tbody><tr class="england"><td class="rank"></td><td>England</td>${COLS.map((c) => `<td class="num">${esc(fmt(e[c], MEASURES[c]))}</td>`).join("")}</tr>
      ${have.map((a, i) => row(a, i + 1)).join("")}${few.map((a) => row(a)).join("")}</tbody>`;
    root.querySelectorAll("#table th button").forEach((b) => b.addEventListener("click", () => { measure = b.dataset.m; render(); }));
    drawMap(dept, m, area, nb, have);
  }

  const shade = (t) => { const a = [0xED, 0xE6, 0xD8], b = [0xD8, 0x5A, 0x30]; return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(",")})`; };

  function drawMap(dept, m, area, nb, have) {
    const meas = MEASURES[m], v = D.values[m][dept] || {};
    const vs = have.map((a) => v[a]), lo = Math.min(...vs), hi = Math.max(...vs);
    const t = (x) => hi === lo ? 0.5 : meas.better === "high" ? (hi - x) / (hi - lo) : (x - lo) / (hi - lo);
    let paths = "", top = "";
    for (const a of D.areas) {
      const cls = a === area ? "sel" : nb.has(a) ? "nb" : "";
      const p = `<path d="${D.shapes[a].d}" fill="${v[a] == null ? "var(--grey)" : shade(t(v[a]))}" class="${cls}"><title>${esc(`${a}: ${v[a] == null ? "too few to report" : fmt(v[a], meas)}`)}</title></path>`;
      if (cls) top += p; else paths += p;
    }
    // Labels placed by code: best, worst and your area, nudged apart
    const want = have.length ? [[have[0], "var(--green)"], [have.at(-1), "var(--clay-ink)"]] : [];
    if (area && !want.some(([a]) => a === area)) want.push([area, "var(--ink)"]);
    const placed = []; let labels = "";
    for (const [a, colour] of want) {
      const [cx, cy] = D.shapes[a].c, text = `${short(a)} ${v[a] == null ? "(too few)" : fmt(v[a], meas)}`;
      const w = text.length * 6.2 + 6, h = 14, right = cx < 200;
      let lx = right ? cx + 26 : cx - 26 - w, ly = cy;
      for (let k = 0; k < 40 && placed.some((p) => !(lx + w < p.x || p.x + p.w < lx || ly + h / 2 < p.y - p.h / 2 || p.y + p.h / 2 < ly - h / 2)); k++) ly += (k % 2 ? -1 : 1) * 16 * (k + 1);
      lx = Math.max(2, Math.min(398 - w, lx)); placed.push({ x: lx, y: ly, w, h });
      labels += `<line x1="${cx}" y1="${cy}" x2="${right ? lx - 2 : lx + w + 2}" y2="${ly}"/><circle cx="${cx}" cy="${cy}" r="2.2" fill="var(--ink)"/><text x="${lx}" y="${ly + 4}" fill="${colour}">${esc(text)}</text>`;
    }
    $("#map").innerHTML = `<svg viewBox="-4 -4 408 528" role="img" aria-label="Map of England's 36 local NHS areas shaded by ${esc(meas.label.toLowerCase())}, ${esc(D.departments[dept].plain.toLowerCase())}">${paths}${top}${labels}</svg>`;
    $("#map-caption").textContent = `${D.departments[dept].plain}: ${meas.label.toLowerCase()}, ${meas.when}, by where patients live. ${have.length} areas have a figure; ${36 - have.length} are grey.`;
    $("#legend").innerHTML = have.length ? `<div class="bar" style="background:linear-gradient(90deg, ${shade(0)}, ${shade(1)})"></div>
      <div class="ends"><span>${esc(fmt(meas.better === "high" ? hi : lo, meas))} (better)</span><span>${esc(fmt(meas.better === "high" ? lo : hi, meas))} (worse)</span></div>
      <p style="margin-top:8px"><span class="sw"></span>Too few to report, or figures incomplete</p>` : "";
  }

  function csv(rows, name) {
    const q = (x) => x == null ? "" : /[",\n]/.test(String(x)) ? `"${String(x).replace(/"/g, '""')}"` : String(x);
    const lines = ["# The Waiting Times, the postcode lottery, August 2026. Source: NHS England Referral to Treatment waiting times (OGL v3.0). Blank = too few to report.",
      Object.keys(rows[0]).join(","), ...rows.map((r) => Object.values(r).map(q).join(","))];
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" })); a.download = `${name}.csv`;
    document.body.append(a); a.click(); a.remove();
  }
  const rowsFor = (dept) => [["England", D.england[dept]], ...D.areas.map((a) => [a, Object.fromEntries(COLS.map((c) => [c, D.values[c][dept]?.[a] ?? null]))])]
    .map(([a, r]) => ({ department: D.departments[dept].plain, area: a, pct_waits_under_18_weeks_2026_08: r.a_now, pct_waits_under_18_weeks_2025_08: r.a_then,
      typical_treated_wait_weeks_2026_06_08: r.b_now, pct_waits_over_52_weeks_2026_08: r.c_now, few_treated_flag: low(dept)[a] != null ? "yes" : "" }));
  $("#csv-dept").addEventListener("click", () => csv(rowsFor($("#dept").value), `postcode-lottery-${D.departments[$("#dept").value].plain.toLowerCase().replace(/\W+/g, "-")}-2026-08`));
  $("#csv-all").addEventListener("click", () => csv(deptCodes.flatMap(rowsFor), "postcode-lottery-all-departments-2026-08"));
  render();
})();
