// Try the lock: DriveIQ's own login check (checkAccess in src/worker/core/access.ts, by way of
// site/engine.js), asked about a request you make up. No request leaves the page.
(() => {
  const box = document.querySelector(".trylock"), D = window.DriveIQ;
  if (!box || !D) return;
  const val = n => box.querySelector(`input[name="${n}"]:checked`).value;
  const code = box.querySelector(".code span"), say = box.querySelector(".say"), body = box.querySelector("pre"), reply = box.querySelector(".reply");
  const SAY = JSON.parse(box.dataset.say);
  const ask = async () => {
    const env = val("setup") === "done" ? { ACCESS_TEAM_DOMAIN: "https://your-team.cloudflareaccess.com", ACCESS_AUD: "aud-tag" } : {};
    const token = { none: "", fake: "made-up", good: "signed-by-access" }[val("token")];
    const r = await D.checkAccess({ headers: new Headers(token ? { "cf-access-jwt-assertion": token } : {}) }, env);
    reply.classList.toggle("ok", r.ok);
    code.textContent = r.ok ? "200" : r.status;
    say.textContent = SAY[r.ok ? "ok" : r.code];
    body.textContent = r.ok ? "Your records, your manuals, Aiana." : JSON.stringify({ detail: r.detail, code: r.code }, null, 2);
  };
  box.addEventListener("change", ask);
  ask();
})();
