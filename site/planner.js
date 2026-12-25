// The planner: DriveIQ's own forecast (site/engine.js), on the numbers you type. Everything stays in
// this tab: nothing is sent, and nothing is saved.
(() => {
  const d = document, $ = (s, r = d) => r.querySelector(s), box = $(".plan"), D = window.DriveIQ;
  if (!box || !D) return;
  const rows = [...box.querySelectorAll(".svc li")], miles = $("#p-miles"), name = $("#p-name"), out = $(".card ul", box), who = $(".card .ch b", box), at = $(".card .ch span", box), sum = $(".card .sum", box);
  const fmt = n => Math.round(n).toLocaleString("en-US"), WORD = { overdue: "Overdue", due_soon: "Due soon" };
  const num = el => { const n = parseInt(el.value.replace(/[^\d]/g, ""), 10); return Number.isFinite(n) && n > 0 ? n : null; };
  const nice = s => { const [y, m, x] = s.split("-").map(Number); return new Date(y, m - 1, x).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); };
  const today = () => { const t = new Date(); return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`; };
  const calc = () => {
    const now = num(miles);
    who.textContent = name.value.trim() || "Your car";
    at.textContent = now ? `${fmt(now)} mi` : "";
    if (!now) { out.replaceChildren(); sum.textContent = "Type your odometer reading and the list fills in."; return; }
    const schedule = [], records = [];
    rows.forEach(li => {
      const f = n => $(`[name=${n}]`, li), every = num(f("every")), months = num(f("months"));
      if (!every && !months) return;
      schedule.push({ type: li.dataset.type, name: li.dataset.name, interval_miles: every, interval_months: months });
      const last = num(f("last")), when = f("when").value;
      // A record needs both, the way the app's own form does; a date alone still starts the clock on months.
      if (last || when) records.push({ maintenance_type: li.dataset.type, date_performed: when || null, mileage: last ?? now, partial: !last });
    });
    const list = D.computeUpcoming(schedule, records, now, +box.dataset.soon, today());
    out.replaceChildren(...list.map(u => {
      const li = d.createElement("li"), b = d.createElement("b"), s = d.createElement("span"), n = d.createElement("small");
      const rec = records.find(r => r.maintenance_type === u.type), guess = rec && rec.partial;
      b.textContent = u.name; s.className = `chipst ${u.status}`;
      s.textContent = WORD[u.status] || (guess && u.dueDate ? `Due ${nice(u.dueDate)}` : u.milesRemaining != null ? `${fmt(u.milesRemaining)} mi left` : u.dueDate ? `Due ${nice(u.dueDate)}` : "On schedule");
      const bits = [];
      if (u.dueMileage != null && !guess) bits.push(`at ${fmt(u.dueMileage)} mi`);
      if (u.dueDate) bits.push(`by ${nice(u.dueDate)}`);
      n.textContent = (bits.length ? `Next ${bits.join(", or ")}` : "") + (rec ? "" : ". No record, so it's counted from mile 0");
      li.append(b, s, n);
      return li;
    }));
    const bad = list.filter(u => u.status === "overdue").length, soon = list.filter(u => u.status === "due_soon").length;
    sum.textContent = bad || soon ? [bad && `${bad} overdue`, soon && `${soon} due soon`].filter(Boolean).join(", ") + "." : "Nothing due right now.";
  };
  let wait = 0;
  box.addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(calc, 120); });
  $("[data-print]", box).addEventListener("click", () => print());
  $("[data-demo]", box).addEventListener("click", () => {
    name.value = `${D.DEMO.vehicle.year} ${D.DEMO.vehicle.make} ${D.DEMO.vehicle.model}`; miles.value = D.DEMO.miles;
    rows.forEach(li => {
      const own = { ...D.SCHEDULE.find(s => s.type === li.dataset.type), ...(D.DEMO.schedule[li.dataset.type] || {}) }, r = D.DEMO.records.find(x => x.maintenance_type === li.dataset.type);
      const set = (n, v) => { $(`[name=${n}]`, li).value = v ?? ""; };
      set("every", own.interval_miles); set("months", own.interval_months); set("last", r && r.mileage); set("when", r && r.date_performed);
    });
    calc();
  });
  $("[data-clear]", box).addEventListener("click", () => {
    name.value = miles.value = "";
    rows.forEach(li => { const s = D.SCHEDULE.find(x => x.type === li.dataset.type); for (const [n, v] of [["every", s.interval_miles], ["months", s.interval_months], ["last", ""], ["when", ""]]) $(`[name=${n}]`, li).value = v ?? ""; });
    calc(); miles.focus();
  });
  calc();
})();
