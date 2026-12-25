// The dashboard at the top of DriveIQ's site. It drives one made-up car (site/demo.json), and every
// time the odometer moves it asks DriveIQ's own forecast (site/engine.js, generated from the app's
// source) what's next. Nothing is sent or saved. Without this script the page shows the same car,
// parked, with the answers already printed.
(() => {
  const d = document, $ = (s, r = d) => r.querySelector(s), $$ = (s, r = d) => [...r.querySelectorAll(s)];
  const dash = $(".dash"), D = window.DriveIQ;
  if (!dash || !D) return;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const calm = () => still || d.documentElement.classList.contains("still");
  const NS = "http://www.w3.org/2000/svg", fmt = n => Math.round(n).toLocaleString("en-US");
  const START = D.DEMO.miles, END = +$("#miles").max;
  const schedule = D.SCHEDULE.map(s => ({ ...s, ...(D.DEMO.schedule[s.type] || {}) }));
  const car = { miles: START, records: D.DEMO.records.slice() };
  const G = JSON.parse(dash.dataset.geo);   // the same projection art.py drew the first frame with

  // The demo's calendar moves with its odometer: 1,000 miles is a month.
  const dateAt = miles => {
    const [y, m, day] = D.DEMO.today.split("-").map(Number);
    return new Date(Date.UTC(y, m - 1, day + Math.round((miles - START) / D.DEMO.perMonth * 30.44)));
  };
  const iso = t => t.toISOString().slice(0, 10);
  const nice = s => { const [y, m, x] = s.split("-").map(Number); return `${m}/${x}/${y}`; };
  const forecast = () => D.computeUpcoming(schedule, car.records, Math.round(car.miles), G.soon, iso(dateAt(car.miles)));
  const WORD = { overdue: "Overdue", due_soon: "Due soon" };
  const label = u => WORD[u.status] || (u.milesRemaining != null ? `${fmt(u.milesRemaining)} mi left` : "On schedule");
  const detail = u => u.lastPerformedDate ? `Due at ${fmt(u.dueMileage)} mi · last ${nice(u.lastPerformedDate)}` : "No record on file";

  // --- odometer -------------------------------------------------------------------------------------
  const strips = $$(".drum>span", dash), n = strips.length;
  const odometer = miles => {
    // Like a real one: a wheel turns only while every wheel to its right rolls from 9 to 0.
    let roll = miles % 1;
    for (let i = n - 1, unit = 1; i >= 0; i--, unit *= 10) {
      const digit = Math.floor(miles / unit) % 10;
      strips[i].style.transform = `translateY(${-(digit + roll) * 100 / 11}%)`;
      roll = digit === 9 ? roll : 0;
    }
  };

  // --- the road ---------------------------------------------------------------------------------------
  const dashes = $("[data-dashes]", dash), trees = $("[data-trees]", dash), signs = $("[data-signs]", dash);
  let pos = 0;
  const treeEls = [];
  const el = (tag, attrs, text) => {
    const e = d.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  };
  trees.replaceChildren();
  for (let i = 0; i < 32; i++) { const u = el("use", { href: "#pine" }); trees.append(u); treeEls.push(u); }
  const road = () => {
    const { h, depth, cx, lane, gap, dash: len } = G, off = pos % gap;
    let p = "";
    for (let i = 0; i < 16; i++) {
      const a = Math.max(.9, i * gap - off + .9), b = i * gap - off + .9 + len;
      if (b <= .95) continue;
      const ya = (h + depth / a).toFixed(1), yb = (h + depth / b).toFixed(1);
      p += `M${(cx - lane / a).toFixed(1)} ${ya}L${(cx + lane / a).toFixed(1)} ${ya}L${(cx + lane / b).toFixed(1)} ${yb}L${(cx - lane / b).toFixed(1)} ${yb}z`;
    }
    dashes.setAttribute("d", p);
    let t = 0;
    for (let i = 15; i >= 0; i--) {
      const k = i + Math.floor(pos / gap), z = i * gap - off + 1.3;
      for (const side of [-1, 1]) {
        const j = (k * 7 + (side > 0 ? 3 : 0)) % 5, x = cx + side * (900 + j * 130) / z, tall = (250 + (k * 37 + side * 11 + 90) % 90) / z, u = treeEls[t++];
        u.setAttribute("x", (x - tall / 4).toFixed(1)); u.setAttribute("y", (h + depth / z - tall).toFixed(1));
        u.setAttribute("width", (tall / 2).toFixed(1)); u.setAttribute("height", tall.toFixed(1));
      }
    }
  };
  const faces = new Map();
  const face = (key, lines) => {
    if (faces.has(key)) return faces.get(key);
    const g = el("g", {}), tall = 34 + 46 * lines.length, top = -150 - tall, w = G.signW;
    g.append(el("path", { class: "post", d: `M-120 0V${top + 20}M120 0V${top + 20}` }),
      el("rect", { class: "signb", x: -w / 2, y: top, width: w, height: tall, rx: 14 }),
      el("rect", { class: "signl", x: -w / 2 + 9, y: top + 9, width: w - 18, height: tall - 18, rx: 8 }));
    lines.forEach((s, i) => g.append(el("text", { class: i === lines.length - 1 ? "signmi" : "signtx", x: 0, y: top + 54 + 46 * i, "text-anchor": "middle" }, s)));
    faces.set(key, g);
    return g;
  };
  const drawSigns = list => {
    const by = new Map();
    for (const u of list) if (u.dueMileage > car.miles - 40) by.set(u.dueMileage, [...(by.get(u.dueMileage) || []), u.name]);
    const show = [...by].sort((a, b) => b[0] - a[0]).map(([due, names]) => {
      const z = 1.15 + (due - car.miles) / G.perZ;
      if (z > 26) return null;
      const g = face(`${due}|${names}`, [...names.slice(0, 2), `${fmt(due)} mi`]);
      g.setAttribute("transform", `translate(${(G.cx + G.signX / z).toFixed(1)} ${(G.h + G.depth / z).toFixed(1)}) scale(${(1 / z).toFixed(4)})`);
      return g;
    }).filter(Boolean);
    signs.replaceChildren(...show);
  };

  // --- lamps, dials, cards, and the road ahead further down the page ----------------------------------
  const lamps = new Map($$(".lamps button", dash).map(b => [b.dataset.type, b]));
  const readout = $(".readout", dash), next = $(".nextup"), chip = $(".odo"), posts = $(".posts");
  const needle = (cls, frac, text) => {
    const box = $(cls, dash);
    $("[data-needle]", box).style.transform = `rotate(${(-130 + 260 * Math.min(1, Math.max(0, frac))).toFixed(1)}deg)`;
    $("[data-value]", box).textContent = text;
  };
  let picked = null, order = "", cards = new Map(), fresh = null;
  const tell = u => { readout.textContent = `${u.name} · ${label(u)} · ${detail(u)}`; };
  const cardFor = u => {
    let c = cards.get(u.type);
    if (!c) {
      const li = d.createElement("li"), h = d.createElement("h3"), s = d.createElement("span"), p = d.createElement("p"), b = d.createElement("button");
      s.className = "chipst"; b.className = "logit"; b.type = "button"; b.textContent = "Log service";
      h.textContent = u.name; b.setAttribute("aria-label", `Log service: ${u.name}`);
      b.addEventListener("click", () => log(u.type));
      li.append($("svg", lamps.get(u.type)).cloneNode(true), h, s, p, b);
      cards.set(u.type, c = { li, s, p });
    }
    c.li.dataset.s = u.status; c.s.textContent = label(u); c.p.textContent = detail(u);
    return c.li;
  };
  const render = (settled = false) => {
    const list = forecast(), due = list.filter(u => u.status !== "ok"), ahead = list.filter(u => u.milesRemaining > 0 && u.status !== "overdue");
    odometer(car.miles);
    $(".when", dash).textContent = dateAt(car.miles).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
    const first = ahead[0];
    needle(".next", first ? first.milesRemaining / 5000 : 1, first ? fmt(first.milesRemaining) : "0");
    needle(".need", due.length / list.length, String(due.length));
    list.forEach(u => {
      const b = lamps.get(u.type);
      if (!b || b.dataset.said === u.status) return;
      b.dataset.s = b.dataset.said = u.status;
      b.setAttribute("aria-label", `${u.name}: ${WORD[u.status] || "On schedule"}`);
    });
    drawSigns(list);
    const six = list.slice(0, 6), key = six.map(u => u.type).join();
    const lis = six.map(cardFor);
    if (key !== order) {
      const hadFocus = next.contains(d.activeElement) ? d.activeElement : null;
      next.replaceChildren(...lis);
      if (hadFocus && next.contains(hadFocus)) hadFocus.focus({ preventScroll: true });
      order = key;
    }
    const worst = due.some(u => u.status === "overdue") ? "overdue" : due.length ? "due_soon" : "ok";
    if (chip) { chip.dataset.s = worst; $("span", chip).textContent = `${fmt(car.miles)} mi`; }
    $("#need").textContent = due.length ? `${due.length} need${due.length === 1 ? "s" : ""} attention` : "Nothing due right now";
    if (posts) road2(list);
    if (picked) tell(list.find(u => u.type === picked));
    slider.value = car.miles;
    slider.setAttribute("aria-valuetext", `${fmt(car.miles)} miles`);
    if (settled) $(".dash .live").textContent = `${fmt(car.miles)} miles. ${due.length ? due.map(u => `${u.name}: ${label(u)}`).join(". ") : "Nothing due right now"}.`;
  };
  const rows = new Map();
  const road2 = list => {
    const lis = list.map(u => {
      let r = rows.get(u.type);
      if (!r) {
        const li = d.createElement("li"), b = d.createElement("b"), t = d.createElement("span"), i = d.createElement("i"), s = d.createElement("span");
        t.className = "trk"; t.append(i); s.className = "chipst"; b.textContent = u.name;
        li.append(b, t, s);
        rows.set(u.type, r = { li, i, s });
      }
      const used = u.intervalMiles ? Math.min(1, Math.max(0, 1 - u.milesRemaining / u.intervalMiles)) : 0;
      r.li.dataset.s = u.status; r.s.textContent = label(u);
      r.i.style.setProperty("--w", `${(u.status === "overdue" ? 100 : used * 100).toFixed(1)}%`);
      return r.li;
    });
    const key = list.map(u => u.type).join();
    if (posts.dataset.order !== key) { posts.replaceChildren(...lis); posts.dataset.order = key; }
    $$("[data-carmiles]").forEach(e => { e.textContent = fmt(car.miles); });
  };

  // --- driving ------------------------------------------------------------------------------------------
  const slider = $("#miles"), pedal = $(".pedal", dash);
  let speed = 0, held = false, target = null, raf = 0, last = 0;
  const step = now => {
    const dt = Math.min(.05, (now - last) / 1000 || .016);
    last = now;
    if (target != null) {
      const gap = target - car.miles;
      speed = Math.min(1500, Math.max(60, gap * 2.6));
      if (gap <= 1) { car.miles = target; target = null; speed = 0; }
    } else speed += ((held ? 950 : 0) - speed) * Math.min(1, dt * (held ? 1.6 : 3.4));
    car.miles = Math.min(END, car.miles + (target != null && car.miles + speed * dt > target ? target - car.miles : speed * dt));
    if (car.miles >= END) { speed = 0; held = false; pedal.classList.remove("down"); }
    pos += Math.min(speed / 60, 13) * dt;
    road();
    const moving = held || target != null || speed > 6;
    if (!moving) { car.miles = Math.round(car.miles); speed = 0; }
    render(!moving);
    raf = moving ? requestAnimationFrame(step) : 0;
  };
  const go = () => { if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); } };
  const jump = by => {
    const to = Math.min(END, Math.round((target ?? car.miles) + by));
    if (calm()) { car.miles = to; render(true); return; }
    target = to; go();
  };
  const press = on => {
    if (calm()) { if (on) jump(500); return; }
    if (on === held) return;
    held = on; pedal.classList.toggle("down", on);
    if (on) { target = null; go(); }
  };
  pedal.addEventListener("pointerdown", e => { if (e.button) return; try { pedal.setPointerCapture(e.pointerId); } catch (x) {} press(true); });
  for (const ev of ["pointerup", "pointercancel", "lostpointercapture", "blur"]) pedal.addEventListener(ev, () => { if (held) press(false); });
  pedal.addEventListener("keydown", e => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); if (!e.repeat) press(true); } });
  pedal.addEventListener("keyup", e => { if (held && (e.key === " " || e.key === "Enter")) press(false); });
  // A screen reader's "click" has no press to hold, so it drives 500 miles.
  pedal.addEventListener("click", e => { if (e.detail === 0 && !held) jump(500); });
  pedal.addEventListener("contextmenu", e => e.preventDefault());
  addEventListener("visibilitychange", () => { if (d.hidden) press(false); });
  slider.addEventListener("input", () => {
    const to = Math.max(+slider.min, +slider.value);
    pos += Math.min(3, Math.abs(to - car.miles) / 300);
    held = false; target = null; speed = 0; car.miles = to;
    if (!calm()) road();
    render();
  });
  slider.addEventListener("change", () => render(true));
  $$(".jumps [data-by]", dash).forEach(b => b.addEventListener("click", () => jump(+b.dataset.by)));
  $(".jumps [data-reset]", dash).addEventListener("click", () => {
    held = false; target = null; speed = 0; picked = null;
    Object.assign(car, { miles: START, records: D.DEMO.records.slice() });
    slider.min = START; pick(null); render(true);
  });
  // What the app does when you press Log service on a forecast card: a record, today, at the odometer.
  const log = type => {
    target = null; held = false; speed = 0; car.miles = Math.round(car.miles);
    car.records.unshift({ maintenance_type: type, date_performed: iso(dateAt(car.miles)), mileage: car.miles });
    slider.min = car.miles;
    picked = type; pick(type); render(true);
    next.setAttribute("tabindex", "-1"); next.focus({ preventScroll: true });
    const c = cards.get(type);
    if (c && next.contains(c.li)) { c.li.classList.add("fresh"); setTimeout(() => c.li.classList.remove("fresh"), 800); }
  };
  const pick = type => lamps.forEach((b, t) => b.setAttribute("aria-pressed", String(t === type)));
  const first = readout.textContent;
  lamps.forEach((b, t) => b.addEventListener("click", () => {
    picked = picked === t ? null : t; pick(picked);
    if (picked) tell(forecast().find(u => u.type === t)); else readout.textContent = first;
  }));

  road(); render();
  // The first time the dashboard scrolls into view, the car pulls up to where the page says it is.
  if (!calm() && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      io.disconnect();
      if (car.miles !== START || held || target != null) return;
      car.miles = START - 640; target = START; go();
    }), { threshold: .35 });
    io.observe($(".cluster", dash));
  }
  window.DriveIQDemo = { car, render, log, forecast };
})();
