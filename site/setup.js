// The setup guide: ticks you can come back to (kept in this browser only), the Access helper, which
// runs DriveIQ's own normalizeTeamDomain, and the search box over the troubleshooting table.
(() => {
  const d = document, D = window.DriveIQ, KEY = "driveiq-setup";
  const boxes = [...d.querySelectorAll(".todo input[type=checkbox]")];
  if (!boxes.length) return;
  let done = new Set();
  try { done = new Set(JSON.parse(localStorage.getItem(KEY) || "[]")); } catch (e) {}
  const count = () => d.querySelectorAll(".stop").forEach(s => {
    const all = [...s.querySelectorAll(".todo input")], n = all.filter(b => b.checked).length, p = s.querySelector(".prog");
    if (p) p.textContent = n === all.length ? `All ${all.length} done` : `${n} of ${all.length} done`;
    s.classList.toggle("all", n === all.length);
  });
  boxes.forEach(b => {
    b.checked = done.has(b.id);
    b.addEventListener("change", () => {
      if (b.checked) done.add(b.id); else done.delete(b.id);
      try { localStorage.setItem(KEY, JSON.stringify([...done])); } catch (e) {}
      count();
    });
  });
  count();
  const reset = d.querySelector("[data-untick]");
  if (reset) reset.addEventListener("click", () => {
    boxes.forEach(b => { b.checked = false; }); done.clear();
    try { localStorage.removeItem(KEY); } catch (e) {}
    count();
  });

  const inp = d.getElementById("jwks"), out = d.querySelector(".helper .out");
  if (inp && D) {
    const code = out.querySelector("code"), say = out.querySelector("span"), copy = out.querySelector("button");
    const run = () => {
      const v = inp.value.trim(), got = v && D.normalizeTeamDomain(v), ok = got && /^https:\/\/[\w-]+\.cloudflareaccess\.com$/.test(got);
      code.hidden = copy.hidden = !ok;
      code.textContent = ok ? got : "";
      say.textContent = !v ? "" : ok ? "ACCESS_TEAM_DOMAIN is" : "That doesn't look like a JWKS address. It ends in .cloudflareaccess.com/cdn-cgi/access/certs.";
    };
    inp.addEventListener("input", run);
    copy.addEventListener("click", () => navigator.clipboard && navigator.clipboard.writeText(code.textContent).then(() => {
      copy.textContent = "Copied"; setTimeout(() => { copy.textContent = "Copy"; }, 1600);
    }));
    run();
  }

  const q = d.getElementById("symptom"), rows = [...d.querySelectorAll("#trouble tbody tr")], n = d.querySelector(".find .n");
  if (q) q.addEventListener("input", () => {
    const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    let k = 0;
    rows.forEach(r => { const hit = words.every(w => r.textContent.toLowerCase().includes(w)); r.hidden = !hit; if (hit) k++; });
    n.textContent = !words.length ? "" : k ? `${k} of ${rows.length} match` : "Nothing matches. Try one word from the message you see.";
  });
})();
