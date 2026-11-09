// Netlify Forms without leaving the page: votes, "was this useful?" and questions.
// Each form also exists as static HTML in the page, so Netlify detects it at deploy.
(function () {
  const encode = (data) => new URLSearchParams(data).toString();
  const post = (data) => fetch("/", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: encode(data) });

  // Votes: one per theme per browser session, kept in sessionStorage so a double tap doesn't count twice
  document.querySelectorAll("[data-vote]").forEach((btn) => {
    const id = btn.dataset.vote, key = `voted:${id}`, note = btn.parentElement.querySelector(".thanks");
    let voted = false;
    try { voted = sessionStorage.getItem(key) === "1"; } catch (e) {}
    if (voted) { btn.disabled = true; note.textContent = "Thanks, counted"; }
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      try {
        const r = await post({ "form-name": "votes", theme: id, "bot-field": "" });
        if (!r.ok) throw new Error(r.status);
        note.textContent = "Thanks, counted";
        try { sessionStorage.setItem(key, "1"); } catch (e) {}
      } catch (e) { note.textContent = "Didn't send. Try again?"; btn.disabled = false; }
    });
  });

  // Useful: yes / no
  document.querySelectorAll("form.useful").forEach((form) => {
    form.addEventListener("click", async (ev) => {
      const b = ev.target.closest("button[value]");
      if (!b) return;
      ev.preventDefault();
      form.querySelectorAll("button").forEach((x) => (x.disabled = true));
      try {
        const r = await post({ "form-name": "useful", page: form.dataset.page, answer: b.value, "bot-field": "" });
        if (!r.ok) throw new Error(r.status);
        form.innerHTML = `<p class="done-msg" role="status">Thanks, that helps.</p>`;
      } catch (e) { form.querySelectorAll("button").forEach((x) => (x.disabled = false)); }
    });
  });

  // Questions: free text
  document.querySelectorAll("form.ask").forEach((form) => {
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const text = form.querySelector("textarea").value.trim();
      if (!text) { form.querySelector("textarea").focus(); return; }
      const btn = form.querySelector("button[type=submit]");
      btn.disabled = true;
      try {
        const r = await post({ "form-name": "questions", page: form.dataset.page, question: text, "bot-field": form.querySelector("[name=bot-field]").value });
        if (!r.ok) throw new Error(r.status);
        form.innerHTML = `<p class="done-msg" role="status">Thanks. We read every one, and the best questions become the next week's theme.</p>`;
      } catch (e) { btn.disabled = false; form.querySelector(".status-msg").textContent = "Didn't send. Try again?"; }
    });
  });
})();
