// Tracking for the holding page, the postcode lottery, the release pages and the monthly report: one JSON event per thing a visitor does, through the
// event-log function to the event-log form. No identifiers, no cookies, never the postcode.
//
// arrival, worked out once per visit: "shared-link" when the visitor came in on a copied link (?via=share), "post" when
// ?via= is one of the posts' tags (listed in the page by the build, from posts.json), otherwise "direct". A direct
// visitor is never given a tag. Shared-link arrivals per hundred visitors is the measure of whether a page gets passed on.
//
// Leaving yourself out: open any page with ?me=1 and this browser sends nothing from then on (a flag in this browser's
// localStorage, never sent anywhere); ?me=0 turns it off. Nothing about it reaches the event log.
(function () {
  "use strict";
  const me = new URLSearchParams(location.search).get("me");
  try {
    if (me === "1") localStorage.setItem("twt.me", "1");
    else if (me === "0") localStorage.removeItem("twt.me");
  } catch (e) {}
  let quiet = false;
  try { quiet = localStorage.getItem("twt.me") === "1"; } catch (e) {}
  const body = document.body;
  const page = body.dataset.page, area = body.dataset.area || "none";
  const postTags = (body.dataset.postTags || "").split(",").filter(Boolean);
  const store = {
    get(k) { try { return JSON.parse(sessionStorage.getItem(k)); } catch (e) { return null; } },
    set(k, v) { try { sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
    take(k) { const v = this.get(k); try { sessionStorage.removeItem(k); } catch (e) {} return v; },
  };
  let visit = store.get("twt.arrival"), first = false;
  if (!visit) {
    first = true;   // the page this visit landed on: counting these counts visitors, without identifying anyone
    const via = new URLSearchParams(location.search).get("via");
    visit = via === "share" ? { arrival: "shared-link", via: "share" } : postTags.includes(via) ? { arrival: "post", via } : { arrival: "direct", via: null };
    store.set("twt.arrival", visit);
  }

  function emit(type, extra = {}) {
    if (quiet) return;
    const ev = { type, page, area, via: visit.via, arrival: visit.arrival, ts: new Date().toISOString(), ...extra };
    if (body.dataset.release) ev.release = body.dataset.release;   // the release pages say which month
    fetch("/.netlify/functions/event-log", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(ev), keepalive: true }).catch(() => {});
  }
  window.TWT = { emit, remember: (how) => store.set("twl.how", how) };

  // How a visitor got to an area page: the way they chose it on the last page (postcode, list, compare), or else how
  // the visit began (a post's link, a shared link, a link from anywhere else)
  if (area !== "none") {
    const how = store.take("twl.how") || { "shared-link": "shared-link", post: "post-link" }[visit.arrival] || "link";
    emit("area-view", first ? { how, first } : { how });
  } else emit("page-view", first ? { first } : {});

  document.addEventListener("click", (e) => {
    const f = e.target.closest("[data-f]");
    if (f) emit("follow-click", { channel: f.dataset.f });
  });
})();
