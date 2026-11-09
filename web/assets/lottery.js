// The postcode lottery: the area list, the postcode box, compare and copy link. Every figure on the page is written
// at build time from the analysis's checked data (web/lottery_pages.py); the compare blocks redraw from the same
// figures, embedded in the page. Nothing here computes a figure.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const emit = (type, extra) => window.TWT && window.TWT.emit(type, extra);   // assets/track.js
  let tt;
  const toast = (m) => { const t = $("toast"); t.textContent = m; t.classList.add("on"); clearTimeout(tt); tt = setTimeout(() => t.classList.remove("on"), 2400); };
  const remember = (how) => window.TWT && window.TWT.remember(how);

  // ---------------------------------------------------------------- the area list
  const list = $("areaList"), filter = $("af"), toggle = $("pickT");
  function openList(focus) {
    list.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
    if (focus) filter.focus();
  }
  toggle.addEventListener("click", () => {
    if (list.hidden) { emit("picker-open"); openList(true); } else { list.hidden = true; toggle.setAttribute("aria-expanded", "false"); }
  });
  filter.addEventListener("input", () => {
    const q = filter.value.trim().toLowerCase();
    let shown = 0;
    $("al").querySelectorAll("li").forEach((li) => { const hit = !q || li.textContent.toLowerCase().includes(q); li.hidden = !hit; shown += hit; });
    $("alNone").hidden = shown > 0;
  });
  $("al").addEventListener("click", (e) => { if (e.target.closest("a")) remember("picker"); });

  // ---------------------------------------------------------------- the postcode box
  // The postcode goes to our own function (netlify/functions/postcode.mjs) in a POST body, which asks postcodes.io and
  // answers with the area's ONS code only. Whenever it can't answer, the area list opens, with no error language.
  const codes = JSON.parse($("areaCodes").textContent);
  const msg = (h) => { $("lookMsg").innerHTML = h ? `<p class="msg">${h}</p>` : ""; };
  const FULL = /^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$/;
  async function lookup() {
    const raw = $("pc").value.trim().toUpperCase().replace(/\s+/g, "");
    msg("");
    if (!raw) { $("pc").focus(); return msg("Type a postcode, or choose your area from the list."); }
    let result;
    if (!FULL.test(raw)) result = "not-recognised";
    else {
      $("go").disabled = true;
      $("go").setAttribute("aria-busy", "true");
      try {
        const r = await fetch("/.netlify/functions/postcode", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ postcode: raw }), signal: AbortSignal.timeout(5000) });
        const a = r.ok ? await r.json() : { result: "service-down" };
        result = a.result === "found" && !codes[a.ons] ? "service-down" : a.result;
        if (result === "found") { emit("lookup", { result }); remember("postcode"); location.href = `/postcode-lottery/${codes[a.ons]}`; return; }
      } catch (e) { result = "service-down"; }
      finally { $("go").disabled = false; $("go").removeAttribute("aria-busy"); }
    }
    emit("lookup", { result });
    if (result === "outside-england") return msg("This covers England only. Health data for Scotland, Wales and Northern Ireland is published separately.");
    if (result === "not-recognised") { msg("We couldn't find that postcode. Check it, or choose your area from the list."); return openList(false); }
    openList(true);   // service down: the list, as if that were the plan all along
  }
  $("go").addEventListener("click", lookup);
  $("pc").addEventListener("keydown", (e) => { if (e.key === "Enter") lookup(); });

  // ---------------------------------------------------------------- an area page: copy link, compare
  const lk = $("lk");
  if (lk) lk.addEventListener("click", async () => {
    const url = `${location.origin}/postcode-lottery/${lk.dataset.slug}?via=share`;
    try { await navigator.clipboard.writeText(url); toast("Link copied"); }
    catch (e) {
      lk.insertAdjacentHTML("afterend", `<p class="small" role="status">Copy this link: <input class="search" readonly value="${esc(url)}" aria-label="Link to this page"></p>`);
      lk.nextElementSibling.querySelector("input").select();
    }
    emit("link-copied");
  });

  const dataEl = $("cmpData");
  if (!dataEl) return;
  const D = JSON.parse(dataEl.textContent);
  const by = Object.fromEntries(D.areas.map((a) => [a.s, a]));
  const me = by[D.me];
  let cmp = D.start.slice();
  const BLOCKS = [
    { title: "Tests and scans", sub: "share waiting over six weeks", k: "t", unit: "%", plain: false },
    { title: "Hospital treatment", sub: "typical wait, waits still on the list", k: "h", unit: " wks", plain: false },
    { title: "GP appointments", sub: "seen the same day they were booked", k: "g", unit: "%", plain: true },
  ];

  function render() {
    $("cmpchips").innerHTML = `<span class="ctag me">${esc(me.n)}</span>` +
      cmp.map((s) => `<button type="button" class="ctag" data-rm="${s}" aria-label="Remove ${esc(by[s].n)}">${esc(by[s].n)} <span aria-hidden="true">×</span></button>`).join("") +
      (cmp.length < 3 ? `<button type="button" class="ctag" id="cmpAddBtn" aria-expanded="false" aria-controls="cmpAdd">+ Add an area</button>` : "");
    $("cmpbody").innerHTML = BLOCKS.map((b) => {
      const rows = [{ n: me.n, v: me[b.k], me: true }, ...cmp.map((s) => ({ n: by[s].n, v: by[s][b.k], s })), { n: "England", v: D.eng[b.k], en: true }]
        .sort((x, y) => (y.v ?? -1) - (x.v ?? -1));
      const max = Math.max(...rows.map((r) => r.v || 0)) || 1;
      return `<div class="cblock${b.plain ? " plain" : ""}"><h3>${b.title} <span>${b.sub}, ${esc(D.month)}</span></h3><ol>` + rows.map((r) =>
        `<li class="crow${r.me ? " me" : r.en ? " en" : ""}${r.v == null ? " nd" : ""}"><div class="top">${r.s ? `<a href="/postcode-lottery/${r.s}" data-open="${r.s}">${esc(r.n)}</a>` : `<span>${esc(r.n)}${r.me ? '<span class="vh"> (this area)</span>' : ""}</span>`}<span>${r.v == null ? "No data" : r.v + b.unit}</span></div>` +
        `<div class="trk" aria-hidden="true"><i style="width:${r.v == null ? 0 : Math.max(1.5, (r.v / max) * 100)}%"></i></div></li>`).join("") + "</ol></div>";
    }).join("");
    const add = $("cmpAddBtn");
    if (add) add.onclick = () => { $("cmpAdd").hidden = false; add.setAttribute("aria-expanded", "true"); listAdd(""); $("cf").focus(); };
  }
  function listAdd(q) {
    q = q.trim().toLowerCase();
    const items = D.areas.filter((a) => a.s !== me.s && !cmp.includes(a.s) && (!q || a.n.toLowerCase().includes(q)));
    $("cl").innerHTML = items.map((a) => `<li><button type="button" data-add="${a.s}">${esc(a.n)}</button></li>`).join("") || `<li><p class="small">No area matches that.</p></li>`;
  }
  $("cf").addEventListener("input", (e) => listAdd(e.target.value));
  $("cl").addEventListener("click", (e) => {
    const b = e.target.closest("[data-add]");
    if (!b) return;
    cmp.push(b.dataset.add);
    $("cmpAdd").hidden = true; $("cf").value = "";
    emit("compare-add", { to: b.dataset.add });
    render();
    ($("cmpAddBtn") || $("cmpchips").lastElementChild).focus();
  });
  $("cmpchips").addEventListener("click", (e) => {
    const b = e.target.closest("[data-rm]");
    if (!b) return;
    cmp = cmp.filter((s) => s !== b.dataset.rm);
    emit("compare-remove", { to: b.dataset.rm });
    render();
    ($("cmpAddBtn") || $("cmpchips").querySelector("button")).focus();
  });
  $("cmpbody").addEventListener("click", (e) => { const a = e.target.closest("[data-open]"); if (a) { remember("compare"); emit("compare-open", { to: a.dataset.open }); } });
  render();
})();
