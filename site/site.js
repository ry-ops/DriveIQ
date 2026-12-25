// DriveIQ's site, built on Rawk On's. Small, dependency-free and optional: every page reads in full without it, and
// every picture shows its final frame until this script decides to play it.
(() => {
  const d = document, root = d.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const ANIMS = "animate,animateTransform,animateMotion,set";

  // Light / dark toggle. The inline script in <head> applied a saved choice before paint.
  const t = d.querySelector(".toggle");
  if (t) {
    const dark = () => root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    const label = () => t.setAttribute("aria-pressed", String(dark()));
    label();
    t.addEventListener("click", () => {
      root.dataset.theme = dark() ? "light" : "dark";
      try { localStorage.setItem("theme", root.dataset.theme); } catch (e) {}
      label();
    });
  }

  // Scenes move once, when one scrolls into view it plays, then holds its
  // final frame. Without IntersectionObserver, or with reduced motion, nothing is armed and every
  // scene simply shows that final frame.
  const still = () => root.classList.contains("still");
  const outer = el => [...el.querySelectorAll("svg")].filter(s => !s.ownerSVGElement);
  const snap = el => outer(el).forEach(s => { try { s.setCurrentTime(1e4); } catch (e) {} });
  const play = s => {
    if (reduce || still()) return;
    s.classList.remove("play");
    void s.getBoundingClientRect();
    s.classList.add("play");
    outer(s).forEach(svg => { try { svg.unpauseAnimations(); svg.setCurrentTime(0); } catch (e) {} });
    s.querySelectorAll(ANIMS).forEach(a => { try { a.beginElement(); } catch (e) {} });
    if (s.dataset.steps) follow(s);
  };

  // Tutorials. Each picture with data-steps has a list of steps beside it. A step is a time in the
  // picture (a fraction of data-dur); clicking it shows the picture as that step ends and holds it
  // there. Play all runs the whole picture again and lights each step as it happens.
  const lists = fig => [...d.querySelectorAll(`[data-for="${fig.id}"]`)];
  const mark = (fig, k) => lists(fig).forEach(l => l.querySelectorAll("button[data-t]").forEach((b, i) => {
    if (i === k) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
  }));
  const stepAt = (fig, frac) => {
    const bs = [...(lists(fig)[0] || d).querySelectorAll("button[data-t]")];
    let k = 0;
    bs.forEach((b, i) => { if (frac >= +b.dataset.t) k = i; });
    return k;
  };
  const follow = fig => {
    const svg = outer(fig).find(s => s.getBoundingClientRect().width > 0) || outer(fig)[0];
    const dur = +fig.dataset.dur;
    if (!svg || !dur) return;
    const id = (fig._follow || 0) + 1;
    fig._follow = id;
    const tick = () => {
      if (fig._follow !== id) return;
      let now = 0;
      try { now = svg.getCurrentTime(); } catch (e) { return; }
      if (svg.animationsPaused()) return;
      if (now >= dur) { mark(fig, -1); return; }
      mark(fig, stepAt(fig, now / dur));
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };
  const seek = (fig, frac) => {
    fig._follow = (fig._follow || 0) + 1;
    fig.classList.add("play");
    const t = frac * +fig.dataset.dur;
    outer(fig).forEach(svg => { try { svg.unpauseAnimations(); svg.setCurrentTime(0); } catch (e) {} });
    fig.querySelectorAll(ANIMS).forEach(a => { try { a.beginElement(); } catch (e) {} });
    outer(fig).forEach(svg => { try { svg.setCurrentTime(t); svg.pauseAnimations(); } catch (e) {} });
  };
  d.querySelectorAll(".tsteps[data-for]").forEach(list => {
    const fig = d.getElementById(list.dataset.for);
    if (!fig) return;
    const live = list.parentElement.querySelector(".live");
    const bs = [...list.querySelectorAll("button[data-t]")];
    bs.forEach((b, i) => {
      b.addEventListener("click", () => {
        const end = +b.dataset.end;
        // Just before the next step starts, or the very end for the last one.
        seek(fig, i === bs.length - 1 ? end : Math.max(+b.dataset.t, end - 0.005));
        mark(fig, i);
        if (live) live.textContent = `Step ${i + 1} of ${bs.length}: ${b.textContent}`;
      });
      b.addEventListener("keydown", e => {
        const j = e.key === "ArrowDown" || e.key === "ArrowRight" ? i + 1 : e.key === "ArrowUp" || e.key === "ArrowLeft" ? i - 1 : -1;
        if (j < 0 || j >= bs.length) return;
        e.preventDefault();
        bs[j].focus();
        bs[j].click();
      });
    });
  });
  d.querySelectorAll(".playall[data-for]").forEach(b => b.addEventListener("click", () => {
    const fig = d.getElementById(b.dataset.for);
    if (!fig) return;
    if (reduce || still()) { seek(fig, 1); mark(fig, -1); return; }
    const live = b.parentElement.querySelector(".live");
    if (live) live.textContent = "Playing all the steps.";
    play(fig);
  }));
  const scenes = [...d.querySelectorAll("[data-scene]")];
  const armed = !reduce && "IntersectionObserver" in window;
  if (armed) {
    root.classList.add("armed");
    scenes.forEach(s => {
      if (s.dataset.scene === "quiet") return;
      const c = d.createElement("div");
      c.className = "ctl";
      const b = d.createElement("button");
      b.type = "button"; b.textContent = "Replay";
      b.setAttribute("aria-label", "Replay this picture");
      b.addEventListener("click", () => play(s));
      c.appendChild(b);
      s.appendChild(c);
    });
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      play(e.target);
      if (!reduce && !still()) e.target.dispatchEvent(new Event("scene:play"));
    }), { threshold: 0.3 });
    scenes.forEach(s => io.observe(s));
  }

  // Counters in the facts row run once.
  const count = el => {
    const end = +el.dataset.count, dp = +(el.dataset.dp || 0);
    const put = v => { el.textContent = v.toFixed(dp); };
    if (reduce || still() || !end) { put(end); return; }
    const t0 = performance.now(), ms = 1100;
    const step = now => {
      const k = Math.max(0, Math.min(1, (now - t0) / ms));  // the first frame can start before t0
      put(k < 1 ? end * (1 - Math.pow(1 - k, 3)) : end);
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  if (armed) {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { io.unobserve(e.target); count(e.target); }
    }));
    d.querySelectorAll("[data-count]").forEach(el => io.observe(el));
  }

  // Pause motion, saved for the next visit. Pausing snaps every picture to its final frame.
  const mo = d.querySelector(".motion");
  if (mo) {
    const sync = () => {
      const off = still();
      mo.setAttribute("aria-pressed", String(off));
      mo.textContent = off ? "Play motion" : "Pause motion";
    };
    sync();
    mo.addEventListener("click", () => {
      root.classList.toggle("still");
      if (still()) scenes.forEach(snap);
      try { localStorage.setItem("motion", still() ? "off" : "on"); } catch (e) {}
      sync();
    });
  }
  // The trip: a car that moves down a road as you move down the page (the landing page only).
  const trip = d.querySelector(".trip");
  if (trip) {
    const links = [...trip.querySelectorAll("a")], bands = links.map(a => d.getElementById(a.hash.slice(1)));
    let queued = false;
    const place = () => {
      queued = false;
      const max = root.scrollHeight - innerHeight;
      // Between two mileposts the car is as far along as the page is between their two sections, so
      // the car is always beside the question you're reading.
      const at = scrollY + innerHeight * .4, tops = bands.map(b => b.getBoundingClientRect().top + scrollY);
      let i = 0;
      while (i < tops.length - 1 && at >= tops[i + 1]) i++;
      const end = i < tops.length - 1 ? tops[i + 1] : root.scrollHeight;
      const p = scrollY >= max - 2 ? 1 : (i + Math.min(1, Math.max(0, (at - tops[i]) / (end - tops[i])))) / (tops.length - 1);
      trip.style.setProperty("--p", Math.min(1, p).toFixed(4));
      links.forEach((a, k) => k === i ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"));
    };
    const ask = () => { if (!queued) { queued = true; requestAnimationFrame(place); } };
    addEventListener("scroll", ask, { passive: true });
    addEventListener("resize", ask);
    place();
  }

  // Print every picture as its final frame.
  let wasStill = false;
  addEventListener("beforeprint", () => { wasStill = still(); root.classList.add("still"); scenes.forEach(snap); });
  addEventListener("afterprint", () => { if (!wasStill) root.classList.remove("still"); });

  // Copy buttons on code blocks.
  if (navigator.clipboard) d.querySelectorAll("pre[data-copy]").forEach(pre => {
    const b = d.createElement("button");
    b.className = "copy"; b.type = "button"; b.textContent = "Copy";
    b.addEventListener("click", () => navigator.clipboard.writeText((pre.querySelector("code") || pre).textContent).then(() => {
      b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy"; }, 1600);
    }));
    pre.appendChild(b);
  });

  // Live star count: public GitHub API, no token, cached for an hour. The number has a reserved
  // slot, so nothing moves when it arrives; if the API is unreachable the buttons just say Star.
  const starEls = d.querySelectorAll("[data-stars]");
  if (starEls.length) {
    const repo = starEls[0].dataset.stars, key = "stars:" + repo;
    const fmt = n => n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1).replace(/\.0$/, "") + "k" : String(n);
    const show = n => starEls.forEach(el => {
      el.textContent = fmt(n);
      el.setAttribute("aria-label", `${n.toLocaleString("en-US")} ${n === 1 ? "star" : "stars"}`);
    });
    let cached = null;
    try { cached = JSON.parse(localStorage.getItem(key) || "null"); } catch (e) {}
    if (cached && typeof cached.n === "number") show(cached.n);
    if (!cached || Date.now() - cached.t > 36e5) {
      fetch("https://api.github.com/repos/" + repo, { headers: { Accept: "application/vnd.github+json" } })
        .then(r => r.ok ? r.json() : Promise.reject(r.status))
        .then(j => {
          if (typeof j.stargazers_count !== "number") return;
          show(j.stargazers_count);
          try { localStorage.setItem(key, JSON.stringify({ n: j.stargazers_count, t: Date.now() })); } catch (e) {}
        })
        .catch(() => { if (!cached) root.classList.add("nostars"); });
    }
  }

  // Share: the native share sheet where the browser has one, and copy link everywhere.
  if (navigator.share) root.classList.add("can-share");
  d.querySelectorAll(".share .native").forEach(b => b.addEventListener("click", () => {
    navigator.share({ title: d.title, url: b.dataset.url }).catch(() => {});
  }));
  d.querySelectorAll(".share .copylink").forEach(b => b.addEventListener("click", () => {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(b.dataset.url).then(() => {
      b.textContent = "Link copied"; setTimeout(() => { b.textContent = "Copy link"; }, 1600);
    });
  }));
})();
