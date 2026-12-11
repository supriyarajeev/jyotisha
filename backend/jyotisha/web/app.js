/* My Janma Patrika web interface.
 *
 * Rule. This file computes nothing astrological. Every sign, Nakshatra, Pada,
 * house and degree shown on screen is read from the backend calculation record.
 * The only fixed table here is the fixed sign layout of the chart, which is a
 * drawing convention (which sign sits in which box), not a calculation.
 */
(function () {
  "use strict";

  var STORE_KEY = "jyotisha.profile.v1";

  // Fixed sign layout. rashi_number -> [row, column] on a 4 by 4 grid.
  // Meena top left, then clockwise.
  var SIGN_CELLS = {
    12: [1, 1], 1: [1, 2], 2: [1, 3], 3: [1, 4],
    4: [2, 4], 5: [3, 4],
    6: [4, 4], 7: [4, 3], 8: [4, 2], 9: [4, 1],
    10: [3, 1], 11: [2, 1]
  };
  var ABBR = { Lagna: "Lg", Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju", Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke" };
  var AYANAMSHA_LABEL = { lahiri: "Lahiri (Chitrapaksha)", krishnamurti: "Krishnamurti (KP)", raman: "B. V. Raman" };

  var state = {
    view: "landing",
    tab: "dashboard",
    form: { birth_date: "", birth_time: "", place: null, fold: null, uncertain: false },
    config: { ayanamsha: "lahiri", node_type: "mean" },
    record: null,
    bundle: null,
    varga: 1,
    chat: [],
    chatBusy: false,
    lessons: null,
    signNames: null,
    confirmed: false,
    selected: "Moon",
    sample: null,
    startError: null,
    showDeg: true,
    sampleMode: false,
    showHouse: true,
    areas: null,
    areaKey: null,
    areaCache: {},
    periods: {},
    dsel: null
  };

  var app = document.getElementById("app");
  var nav = document.getElementById("main-nav");

  /* ---------- helpers ---------- */

  function el(tag, attrs) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        var v = attrs[k];
        if (v === null || v === undefined || v === false) return;
        if (k === "class") node.className = v;
        else if (k === "text") node.textContent = v;
        else if (k.slice(0, 2) === "on") node.addEventListener(k.slice(2), v);
        else if (v === true) node.setAttribute(k, "");
        else node.setAttribute(k, v);
      });
    }
    for (var i = 2; i < arguments.length; i++) append(node, arguments[i]);
    return node;
  }
  function append(node, child) {
    if (child === null || child === undefined || child === false) return;
    if (Array.isArray(child)) { child.forEach(function (c) { append(node, c); }); return; }
    node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
  }

  /* Requests. The free host puts the engine to sleep when idle, and the first request afterwards
     can take up to a minute. So a request that fails to connect, or meets a gateway error, is
     tried again a few times, and a notice explains the wait. Every request is a pure calculation,
     so repeating one is safe. */
  var pending = 0, slowTimer = null, slowNote = document.getElementById("slow-note");
  function begin(quiet) {
    if (quiet) return;                    // type ahead lookups show their own small line and never the engine notice
    pending++;
    if (!slowTimer) slowTimer = window.setTimeout(function () {
      if (pending > 0 && slowNote) {
        slowNote.textContent = "Preparing your chart engine. This may take a little longer on your first visit.";
        slowNote.hidden = false;
      }
    }, 4000);
  }
  function finish(quiet) {
    if (quiet) return;
    pending = Math.max(0, pending - 1);
    if (pending === 0) { window.clearTimeout(slowTimer); slowTimer = null; if (slowNote) slowNote.hidden = true; }
  }
  var READY_WAITS = window.__readyWaits || [1500, 3000, 6000, 10000, 15000, 20000];   // pauses between readiness checks
  var READY_BUDGET = window.__readyBudget || 75000;  // the longest the page waits for the engine to start, in all. Then it says so and offers a retry
  var LIMITS = window.__limits || { health: 8000, quick: 15000, full: 70000 };   // no request may hang. Each has its own limit, in milliseconds
  var RESENDS = 2;                                   // the request itself is sent again at most twice, and only once the engine answers
  function wait(ms) { return new Promise(function (resolve) { window.setTimeout(resolve, ms); }); }
  function fail(kind, message, status, detail) {
    var err = new Error(message); err.kind = kind; err.status = status; err.detail = detail; return err;
  }
  /* fetch that cannot hang. After ms it is aborted and counts as no answer. */
  function timedFetch(path, options, ms) {
    var ctl = window.AbortController ? new AbortController() : null;
    var opts = {}; Object.keys(options || {}).forEach(function (k) { opts[k] = options[k]; });
    if (ctl) opts.signal = ctl.signal;
    var stop = window.setTimeout(function () { if (ctl) ctl.abort(); }, ms);
    return fetch(path, opts).then(function (r) { window.clearTimeout(stop); return r; }, function (e) { window.clearTimeout(stop); throw e; });
  }
  /* The host says this when the service has no running copy at all. Waiting does not help then, so the page says so quickly. */
  function hostDown(res) { return !!res && /no-deploy|suspend/i.test((res.headers && res.headers.get("x-render-routing")) || ""); }
  /* Ask the small health address until it answers with its own reply. Nothing about the visitor is sent. One check runs at a time however
     many requests are waiting. Resolves "ready", "down" when the host reports no running service twice in a row, or "late" when the time ran out. */
  var readying = null;
  function untilReady() {
    if (readying) return readying;
    var n = 0, down = 0, began = Date.now();
    readying = (function check() {
      return timedFetch("/v1/health", { cache: "no-store" }, LIMITS.health).then(function (r) {
        if (hostDown(r)) { down++; return false; }
        down = 0;
        return r.ok ? r.json().then(function () { return true; }, function () { return false; }) : false;   // the host's loading page is not readiness
      }, function () { down = 0; return false; }).then(function (ok) {
        if (ok) { engine.ready = true; return "ready"; }
        if (down >= 2) return "down";
        if (n >= READY_WAITS.length || Date.now() - began >= READY_BUDGET) return "late";
        return wait(Math.min(READY_WAITS[n++], Math.max(0, READY_BUDGET - (Date.now() - began)))).then(check);
      });
    })();
    readying.then(function () { readying = null; }, function () { readying = null; });
    return readying;
  }
  function attempt(path, options, n, onWaiting, alive, limit) {
    function later(status) {
      // 502, 503 or 504 with no message of our own, or no answer at all. The host is starting or restarting the engine.
      if (alive && !alive()) throw fail("stale", "Superseded by a newer request.");
      if (navigator.onLine === false) throw fail("offline", "You appear to be offline. Please check your internet connection and try again.");
      if (n >= RESENDS) throw fail("unavailable", "The service is not answering right now. Please try again in a minute.", status);
      engine.ready = false;
      if (onWaiting) onWaiting();
      return untilReady().then(function (state) {
        if (alive && !alive()) throw fail("stale", "Superseded by a newer request.");
        if (state === "down") throw fail("down", "The service is temporarily unavailable. Please try again in a few minutes.", status);
        if (state !== "ready") throw fail("unavailable", "The service did not start in time. Please try again in a minute.", status);
        return attempt(path, options, n + 1, onWaiting, alive, limit);       // the same request, sent again now that the engine answers
      });
    }
    return timedFetch(path, options, limit).then(function (res) {
      return res.json().catch(function () { return null; }).then(function (body) {
        if (res.ok && body === null) return later(res.status);       // the host's own loading page came back in place of an answer. The engine is still starting
        if (res.ok) return body;
        var detail = body && body.detail;
        if (!detail && (res.status === 502 || res.status === 503 || res.status === 504)) return later(res.status);
        if (res.status === 429) throw fail("busy", "Too many requests in a short time. Please wait a minute and try again.", 429, detail);
        var message = (detail && detail.message) || (Array.isArray(detail) && detail[0] && detail[0].msg);
        if (res.status >= 500) throw fail("server", message || "Something went wrong on our side. Please try again.", res.status, detail);
        throw fail("invalid", message || "The details could not be accepted. Please check them and try again.", res.status, detail);
      });
    }, function () { return later(0); });
  }
  function api(path, options, quiet, onWaiting, alive) {
    begin(quiet);
    return attempt(path, options, 0, function () {
      if (!quiet && slowNote) { slowNote.textContent = "Waking the chart engine. After a quiet spell this can take up to a minute. Your details are kept and the page will carry on by itself."; slowNote.hidden = false; }
      if (onWaiting) onWaiting();
    }, alive, quiet ? LIMITS.quick : LIMITS.full).then(function (v) { finish(quiet); return v; }, function (e) { finish(quiet); throw e; });
  }

  function loadSaved() {
    try {
      var raw = window.localStorage.getItem(STORE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) { return null; }
  }
  function save() {
    if (state.sampleMode) return;                    // the sample chart never touches the visitor's saved details
    try {
      window.localStorage.setItem(STORE_KEY, JSON.stringify({
        form: state.form, config: state.config, confirmed: state.confirmed
      }));
    } catch (e) { /* storage unavailable, the session still works */ }
  }
  function hasSaved() {
    var s = loadSaved();
    return !!(s && s.form && (s.form.birth_date || s.form.birth_time || s.form.place));
  }
  function clearSaved() {
    if (state.sampleMode) return;
    try { window.localStorage.removeItem(STORE_KEY); } catch (e) { /* nothing to clear */ }
  }

  function placeLabel(p) {
    if (!p) return "";
    if (p.label) return p.label;                     // City, State or Province, Country, as the place data gives it
    var parts = [p.name];
    if (p.admin1_name) parts.push(p.admin1_name);
    if (p.country_name) parts.push(p.country_name);
    return parts.join(", ");
  }
  function niceDate(iso) {
    var d = new Date(iso + "T00:00:00");
    if (isNaN(d)) return iso;
    return d.toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
  }
  function niceTime(hms) {
    var m = /^(\d{2}):(\d{2})/.exec(hms || "");
    if (!m) return hms;
    var h = +m[1], suffix = h < 12 ? "am" : "pm", h12 = h % 12 === 0 ? 12 : h % 12;
    return h12 + "." + m[2] + " " + suffix + " (" + m[1] + "." + m[2] + " on a 24 hour clock)";
  }
  function points(rec) {
    return [rec.lagna].concat(Object.keys(rec.grahas).map(function (k) { return rec.grahas[k]; }));
  }
  function signNamesFrom(rec) {
    // Sign names come from the backend record where present. The chart needs all 12,
    // so the remaining labels come from the backend conventions endpoint.
    var names = {};
    points(rec).forEach(function (p) { names[p.rashi_number] = p.rashi; });
    return names;
  }

  /* Optional visit counting. Runs only when the operator has switched it on. Sends a fixed
     page or event name and nothing else. Birth details, charts and questions are never sent. */
  var COUNTING = !!document.querySelector('meta[name="visit-counter"]');
  function track(name, isEvent) {
    try {
      if (!COUNTING || !window.goatcounter || typeof window.goatcounter.count !== "function") return;
      window.goatcounter.count({ path: name, title: "My Janma Patrika", referrer: "", event: !!isEvent });
    } catch (e) { /* counting must never break the page */ }
  }
  /* Usage events. Every call is one fixed name from this list and nothing else, so no birth detail can be sent.
     no_session makes each successful action count, including repeats by the same visitor. */
  var EVENTS = { chart: "birth-chart-generated", kundali: "pdf-download-option-1", essential: "pdf-download-option-2",
    comprehensive: "pdf-download-option-3", zip: "pdf-download-all-zip", single: "pdf-download-single-chart", question: "question-asked" };
  function trackEvent(key) {
    try {
      var name = EVENTS[key];
      if (state.sampleMode) return;                  // looking at the sample chart is not usage of one's own chart
      if (!name || !COUNTING || !window.goatcounter || typeof window.goatcounter.count !== "function") return;
      window.goatcounter.count({ path: name, title: name, referrer: "", event: true, no_session: true });
    } catch (e) { /* counting must never break the page */ }
  }

  /* Engine readiness. The free host puts the engine to sleep when idle. A light health request wakes it in the
     background while the visitor reads the page. One request at a time, longer waits between tries, and a fixed
     number of tries, so it never pings forever. A health request calculates nothing and counts nothing. */
  var engine = { ready: false, busy: false, tries: 0, timer: null, note: null };
  var WAKE_WAITS = [2000, 4000, 8000, 15000, 30000, 30000];          // milliseconds between tries. About 90 seconds in all
  function engineNote(show, text) {
    if (!engine.note) {
      engine.note = el("div", { class: "engine-note", role: "status", hidden: true });
      document.body.appendChild(engine.note);
    }
    engine.note.hidden = !show;
    if (text) engine.note.textContent = text;
  }
  function wakeEngine(visible) {
    if (engine.ready || engine.busy) return;
    engine.busy = true; engine.tries = 0;
    var noteTimer = null;                 // readiness is tracked silently. A notice appears only when a calculation is waiting
    (function attempt() {
      var ctl = window.AbortController ? new AbortController() : null;
      var stop = window.setTimeout(function () { if (ctl) ctl.abort(); }, 10000);
      fetch("/v1/health", { cache: "no-store", signal: ctl ? ctl.signal : undefined })
        .then(function (res) { if (!res.ok) throw new Error("not ready"); return res.json(); })
        .then(function () {
          window.clearTimeout(stop); window.clearTimeout(noteTimer);
          engine.ready = true; engine.busy = false; engineNote(false);
        })
        .catch(function () {
          window.clearTimeout(stop);
          if (engine.tries >= WAKE_WAITS.length) {
            engine.busy = false; window.clearTimeout(noteTimer);
            engineNote(false);
            return;
          }
          engine.timer = window.setTimeout(attempt, WAKE_WAITS[engine.tries++]);
        });
    })();
  }

  function go(view, tab) {
    state.view = view;
    if (tab) state.tab = tab;
    // The open tab is kept in the address, as a tab name and nothing else, so Back, Forward and a saved link work.
    try {
      var want = view === "app" ? "#" + state.tab : "";
      if ((window.location.hash || "") !== want) window.history.pushState(null, "", want || window.location.pathname);
    } catch (e) { /* the page works without history */ }
    track("/" + view + (view === "app" ? "/" + state.tab : ""));
    if (engine.note) engineNote(false);
    render();
    window.scrollTo(0, 0);
    app.focus({ preventScroll: true });
  }

  /* ---------- calculation ---------- */

  function calculate() {
    var f = state.form;
    var body = {
      birth_date: f.birth_date,
      birth_time: !f.birth_time && f.uncertain ? "12:00:00" : f.birth_time.length === 5 ? f.birth_time + ":00" : f.birth_time,
      latitude: f.place.latitude,
      longitude: f.place.longitude,
      place_name: placeLabel(f.place),
      timezone_id: f.place.timezone_id || null,
      config: state.config
    };
    if (f.fold === 0 || f.fold === 1) body.fold = f.fold;
    state.lastBody = body;
    return api("/v1/chart", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
    }).then(function (bundle) {
      state.bundle = bundle;
      state.record = bundle.record;
      state.lessons = null; state.areas = null; state.areasError = null; state.areaCache = {}; state.periods = {}; state.dsel = null;
      state.downloads = {};
      return bundle.record;
    });
  }

  function fmtDay(iso) {
    var d = new Date(iso);
    if (isNaN(d)) return iso;
    return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
  }
  function ordinal(n) {
    var t = n % 100, u = n % 10;
    return n + (t >= 11 && t <= 13 ? "th" : u === 1 ? "st" : u === 2 ? "nd" : u === 3 ? "rd" : "th");
  }

  /* ---------- navigation ---------- */

  // Ordered as a reader's journey. Identity, the chart, what it means, questions, timing, then the technical detail.
  var TABS = [["dashboard", "Overview"], ["kundli", "Birth Chart"], ["areas", "Life Areas"], ["ask", "Ask Jyotisha"],
    ["dasha", "Dasha"], ["planets", "Planets"], ["learn", "Learn"], ["downloads", "Downloads"], ["settings", "Settings"]];
  function tabFromAddress() {
    var h = (window.location.hash || "").replace(/^#/, "");
    for (var i = 0; i < TABS.length; i++) if (TABS[i][0] === h) return h;
    return null;
  }

  function renderNav() {
    nav.textContent = "";
    var show = state.view === "app" && state.record;
    nav.hidden = !show;
    if (!show) return;
    TABS.forEach(function (t) {
      if (state.sampleMode && t[0] === "settings") return;       // the sample has no settings of its own
      nav.appendChild(el("button", {
        type: "button", text: t[1], "data-tab": t[0], "aria-current": state.tab === t[0] ? "page" : null,
        onclick: function () { go("app", t[0]); }
      }));
    });
    var current = nav.querySelector('[aria-current="page"]');
    if (current && current.scrollIntoView) current.scrollIntoView({ block: "nearest", inline: "center" });
  }

  function post(path, extra) {
    return api(path, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({}, state.lastBody, extra || {})) });
  }

  /* ---------- small builders ---------- */

  function convRow(k, v) { return el("li", null, el("span", { text: k }), el("span", { text: v })); }
  function h4(text) { return el("h4", { text: text }); }
  function list(items) { return el("ul", null, items.map(function (t) { return el("li", { text: t }); })); }

  var RATING_SHORT = { "Strong supporting indications": "Strong Support", "Supporting indications": "Supportive", "Mixed indications": "Mixed",
    "Notable challenges or qualifications": "Challenges", "Insufficient evidence for a firm assessment": "Insufficient Evidence" };
  function ratingPill(rating) {
    if (!rating) return null;
    var cls = /^(Strong supporting|Supporting)/.test(rating) ? "good" : /^Mixed/.test(rating) ? "mid" : "";
    // Short words on the badge. The engine's classification and its full wording are untouched. The full wording stays as the tooltip and for screen readers.
    var short = RATING_SHORT[rating] || rating;
    return el("span", { class: "pill rating " + cls, text: short, title: rating, "aria-label": rating, "data-rating": rating });
  }

  function dataTable(t, opts) {
    opts = opts || {};
    var wide = t.columns.length > 6;
    var table = el("table", { class: "data" + (t.columns.length > 4 ? " stack" : " compact") + (wide ? " wide" : "") },
      el("thead", null, el("tr", null, t.columns.map(function (c) { return el("th", { scope: "col", text: c }); }))),
      el("tbody", null, t.rows.map(function (row, ri) {
        var last = row[row.length - 1];
        var tr = el("tr", { class: (last === "Now" ? "now" : last === "Past" ? "past" : "") }, row.map(function (cell, i) {
          return el("td", { class: i === 0 ? "name" : "", "data-label": t.columns[i] || "" },
            cell === "Now" ? el("span", { class: "pill now", text: "Now" }) : String(cell));
        }));
        if (opts.onRow) opts.onRow(tr, row, ri);
        return tr;
      })));
    return el("div", { class: "plain-block" },
      t.title ? el("h3", { text: t.title }) : null,
      el("div", { class: "table-scroll" }, table),
      t.note ? el("p", { class: "small muted", style: "margin:.5rem 0 0", text: t.note }) : null);
  }

  /* ---------- landing ---------- */

  function viewLanding() {
    var saved = !!state.record;
    function openChart() { saved ? go("app", "dashboard") : go("form"); }
    function cta() {
      return el("button", { class: "btn", type: "button", "data-action": "start",
        text: saved ? "Open my birth chart" : "Create my birth chart", onclick: openChart });
    }
    function step(n, title, text) {
      return el("li", { class: "step" }, el("span", { class: "step-n", "aria-hidden": "true", text: "0" + n }), el("h3", { text: title }), el("p", { text: text }));
    }
    function feature(title, text) { return el("div", { class: "feature" }, el("h3", { text: title }), el("p", { text: text })); }
    var sampleSlot = el("div", { class: "kundli-wrap", id: "sample-chart" });
    if (state.sample) sampleSlot.appendChild(kundli(state.sample.record, function () {}, 1, state.sample, { selected: null }));
    else sampleSlot.appendChild(el("p", { class: "muted small", style: "text-align:center;padding:4rem 0", text: "Drawing the sample chart" }));
    return [
      state.startError ? el("div", { class: "notice error", role: "alert", style: "margin-bottom:1rem" },
        el("span", { text: state.startError + " " }),
        el("button", { class: "link-btn", type: "button", text: "Try again", onclick: function () { state.startError = null; openSaved(); } })) : null,
      state.deleted ? el("div", { class: "notice", id: "deleted-note", role: "status" },
        el("strong", { text: "Your birth details have been deleted from this browser. " }),
        el("span", { text: "Nothing is kept on our server. Reports you downloaded earlier stay on your device until you delete them yourself." })) : null,
      el("section", { class: "hero" },
        el("div", { class: "hero-text" },
          el("div", { class: "eyebrow", text: "Jyotisha · Vedic astrology" }),
          el("h1", { text: "Your Vedic birth chart, understood in depth." }),
          el("p", { class: "lead", text: "Enter the date, time and place of your birth. My Janma Patrika calculates your Rāśi chart, Nakshatra, divisional charts and Vimshottari Dasha, then reads each area of life from the chart itself." }),
          el("div", { class: "actions" }, cta(),
            el("button", { class: "btn secondary", type: "button", text: "How it is calculated",
              onclick: function () { go("method"); } })),
          el("ul", { class: "trust" },
            el("li", { text: "Free to use" }), el("li", { text: "No account" }), el("li", { text: "Three details only" }), el("li", { text: "Nothing stored on our servers" }))
        ),
        el("div", { class: "hero-chart", id: "sample" },
          sampleSlot,
          el("div", { class: "sample-caption" },
            el("h2", { class: "sample-title", text: "Explore a sample Janma Kundali" }),
            el("p", { class: "small", text: "See how your birth details translate into a Vedic birth chart, with planetary positions, Lagna, Rashi, Nakshatra and Dasha." }),
            el("p", { class: "muted small", id: "sample-disclosure", text: "Illustrative birth details, calculated using the same engine as your chart. Sample chart: 15 January 1990, 6:30 am, Bengaluru \u2014 an invented birth." }),
            state.sample ? el("button", { class: "link-btn sample-link", type: "button", "data-action": "open-sample", text: "Explore sample chart \u2192", onclick: openSample }) : null))
      ),
      el("hr", { class: "rule-gold" }),
      el("section", { class: "about-jyotisha", id: "understanding-jyotisha", "aria-labelledby": "about-title" },
        el("h2", { id: "about-title", text: "Understanding Jyotisha" }),
        el("p", { text: "Jyotisha, traditionally known as Vedic astrology, is an ancient Indian knowledge tradition that studies the relationship between celestial movements and human life. A birth chart, called a Janma Kundali, maps the positions of the planets at the time and place of birth." }),
        el("p", { text: "It offers a traditional framework for exploring personality, life themes, important periods and personal growth. The birth chart brings together several elements, including:" }),
        el("details", { class: "key-elements", id: "key-elements" },
          el("summary", { text: "Explore the key elements of Jyotisha" }),
          el("ul", null, [["Rashi", "Your Moon sign."], ["Nakshatra", "Your birth star."], ["Lagna", "Your ascendant or rising sign."],
            ["Grahas", "The nine traditional planetary influences."], ["Dasha", "Planetary periods used to interpret different phases of life."]].map(function (t) {
            return el("li", null, el("strong", { text: t[0] }), " \u2014 " + t[1]);
          })),
          el("p", { text: "Together, these elements form the foundation of traditional horoscope interpretation." }))),
      el("hr", { class: "rule-gold" }),
      el("section", { "aria-labelledby": "how-title" },
        el("h2", { id: "how-title", class: "center-title", text: "From birth details to a full reading" }),
        el("ol", { class: "steps" },
          step(1, "Enter your birth details", "Date, exact time and place. The place fixes the coordinates and the time zone in force on that day."),
          step(2, "Verify your birth identity", "Check your Janma Rashi, Nakshatra, Pada and Lagna against your family records before going further."),
          step(3, "Explore your chart", "Open the Rāśi chart, each planet, your Dasha periods and all 16 areas of life, or consult the chart with your own questions.")
        )
      ),
      el("hr", { class: "rule-gold" }),
      el("section", { "aria-labelledby": "what-title" },
        el("h2", { id: "what-title", class: "center-title", text: "What your Janma Patrika contains" }),
        el("div", { class: "grid three" },
          feature("Rāśi chart and 12 divisional charts", "Your birth chart in the fixed sign layout, with Navamsa, Dasamsa and ten more Vargas, each clearly labelled."),
          feature("Birth identity", "Janma Rashi, Nakshatra, Pada, Nakshatra lord and Lagna, with the time zone and settings used to reach them."),
          feature("Every planet in detail", "Longitude, sign, house, Nakshatra, dignity, lordship, aspects, conjunctions and its place in each divisional chart."),
          feature("Vimshottari Dasha", "Mahadasha, Antardasha and Pratyantardasha with exact dates, and why each period is read as it is."),
          feature("Sixteen areas of life", "Health, wealth, career, marriage, education, family, spirituality and more \u2014 explored through the houses, planetary lords, Yogas, divisional charts and Dasha timing."),
          feature("Ask Jyotisha", "Ask your own questions. Every answer cites the placements in your chart that it rests on.")
        )
      ),
      el("section", { class: "free-reports", id: "free-reports", "aria-labelledby": "reports-title" },
        el("h2", { id: "reports-title", text: "Three free PDF reports" }),
        el("p", { class: "reports-lead", text: "Choose the level of detail you want. All three are included with your Janma Patrika." }),
        el("ul", { class: "report-list" },
          [["Traditional", "One-page Janma Kundali"], ["Essential", "Key chart details"], ["Comprehensive", "In-depth report"]].map(function (r) {
            return el("li", null, el("span", { class: "doc-icon", "aria-hidden": "true" }),
              el("span", null, el("strong", { text: r[0] }), el("span", { class: "what", text: r[1] })));
          })),
        el("p", { class: "reports-close", id: "reports-close", text: "All three reports are included \u2014 download, save and revisit anytime." })),
      faqSection(hasSaved()),
      el("hr", { class: "rule-gold" }),
      el("section", { class: "grid two", id: "explore" },
        el("div", { class: "card" },
          el("h2", { text: "Calculation method" }),
          el("ul", { class: "convention-list" },
            convRow("Framework", "Parashari Jyotisha"),
            convRow("Zodiac", "Sidereal"),
            convRow("Ayanamsha", "Lahiri (Chitrapaksha)"),
            convRow("Houses", "Whole sign from the Lagna"),
            convRow("Lunar mansions", "27 Nakshatras"),
            convRow("Timing", "Vimshottari Dasha"),
            convRow("Astronomy", "Swiss Ephemeris")
          ),
          el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Read the full methodology", onclick: function () { go("method"); } }))
        ),
        el("div", { class: "card" },
          el("h2", { text: "How to read it" }),
          el("p", { text: "Planetary positions are astronomy. They are calculated with the Swiss Ephemeris and checked against independent references." }),
          el("p", { text: "The readings apply traditional Parashari principles to those positions. Each one shows the placements that support it and the placements that strain it, so you can follow the reasoning." }),
          el("p", { class: "muted", text: "Jyotisha is a traditional interpretive practice. A reading describes tendencies and periods of emphasis and never guarantees an event." }),
          el("div", { class: "actions" }, cta())
        )
      )
    ];
  }

  /* Questions a first time visitor asks. The answers describe what the application really does. The two about deleting and privacy
     are written from the code and the privacy page, and say what is not covered as plainly as what is. */
  var faqState = { open: false, group: null, item: null };   // kept for this visit only. A fresh page load always starts closed
  /* One opening and closing movement for the whole section and for each category. A closed panel is taken out of the page once
     the movement ends, so its contents cannot be reached by keyboard or read out while hidden. */
  function faqFold(button, panel, open) {
    window.clearTimeout(panel._timer);
    button.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) {
      panel.hidden = false;
      void panel.offsetHeight;                       // let the closed state be drawn first, so the opening is seen
      panel.classList.add("open");
    } else {
      panel.classList.remove("open");
      panel._timer = window.setTimeout(function () { panel.hidden = true; }, 260);
    }
  }
  function faqSection(saved) {
    function item(id, q, body) {
      // The page is redrawn when the sample chart arrives or the engine wakes. What the visitor had opened stays open through that.
      var node = el("details", { class: "faq-item", id: "faq-" + id, open: faqState.item === id }, el("summary", { text: q }),
        el("div", { class: "faq-answer" }, (Array.isArray(body) ? body : [body]).map(function (b) { return typeof b === "string" ? el("p", { text: b }) : b; })));
      // One answer at a time. The others close in the same instant the click lands, before this one opens.
      node.firstChild.addEventListener("click", function () {
        var opening = !node.open;
        faqState.item = opening ? id : null;
        if (opening) [].forEach.call(document.querySelectorAll("#faq details.faq-item[open]"), function (d) { if (d !== node) d.open = false; });
      });
      return node;
    }
    var deleting = ["Open Settings in your chart and choose Delete my birth details. You are shown what will be removed and asked to confirm.",
      "Deleting removes the date, time and place of birth and the calculation settings saved in this browser on this device, and closes the chart that is open. Nothing needs deleting on our server, because your details are never stored there.",
      "Deleting does not remove PDF reports you have already downloaded. Those are files on your own device and stay there until you delete them yourself. It also does not reach another browser or device where you have used this website. Delete them there in the same way."];
    deleting.push(saved ? el("div", null, el("p", { text: "Birth details are saved in this browser now. You can delete them here." }), deleteControl("delete-home", "Delete my saved birth details"))
      : el("p", { id: "faq-nothing-saved", text: "No birth details are saved in this browser at the moment." }));
    var privacy = ["Your birth details are saved only in your own browser, so that your chart opens again on your next visit. To calculate your chart they are sent to our server, which works out the result, returns it and does not save it. There is no database of visitors.",
      "There are no accounts. We do not ask for your name, email address or phone number. Your birth details are not sent to any AI service, advertiser or other outside company. Questions you ask in Ask Jyotisha are answered from your chart and are not saved.",
      "Two limits are worth knowing. The company that hosts the website may keep routine technical logs of its own, which can include a city name typed into the place search. And anyone who uses this browser on this device can open your saved chart until you delete your details in Settings."];
    if (COUNTING) privacy.push("Anonymous visit counts are collected, such as which screen was opened. They never include birth details.");
    privacy.push(el("p", null, el("button", { class: "link-btn", type: "button", text: "Read Privacy and terms", onclick: function () { go("privacy"); } })));
    // Related questions sit together under a quiet label. Nothing is boxed.
    var groups = [
      ["Getting started", [
        item("what", "What is My Janma Patrika?", "My Janma Patrika is a personalized Vedic astrology platform that interprets your birth chart and explores what it may reveal about different areas of your life."),
        item("need", "What information do I need to create my birth chart?", "You need your date of birth, place of birth and time of birth. Accurate birth time helps determine your Ascendant, houses and divisional charts. If you are unsure of your birth time, you can indicate that when entering your details."),
        item("time", "Why is my exact birth time important?", "Birth time influences your Ascendant, house positions and divisional charts. Even a small difference can affect some chart interpretations.")]],
      ["Birth details and website", [
        item("slow", "Why is the website sometimes slow to load?", "The website may take a little longer to load after a period of inactivity because the hosting service needs to restart. Your first visit or chart request may take longer than usual. Please allow it a little time to load and try again if it does not respond."),
        item("city", "Why is the birth city dropdown taking time to appear?", "The first location search may take a little longer while the location service starts up. Please wait for the suggestions to appear and select your birth city from the list. This ensures your chart uses the correct coordinates and historical time zone. Do not proceed with an unselected, manually typed city.")]],
      ["Reports and privacy", [
        item("download", "Should I download my Janma Patrika reports?", "Yes! Once your birth chart is generated, visit the Downloads section and save your Janma Kundali, Essential Janma Patrika and Comprehensive Janma Patrika PDFs. Keep copies for future reference so you can access them even when offline."),
        item("delete", "How can I delete my birth details?", deleting),
        item("private", "Is my birth information private?", privacy)]],
      ["Understanding your chart", [
        item("include", "What will my Janma Patrika include?", "Your reports explore planetary influences, yogas, 16 Life Areas, divisional charts and planetary periods (Dashas), with interpretations based on your individual birth chart."),
        item("areas", "What are the 16 Life Areas?", "They cover themes such as career, wealth, relationships, marriage, children, education, family, property, health, spirituality and important life phases."),
        item("yogas", "What are Yogas and Dashas?", "Yogas are planetary combinations traditionally associated with particular themes or tendencies. Dashas are planetary periods used in Jyotisha to interpret how different influences unfold over time."),
        item("ask", "Can I ask questions about my birth chart?", "Yes. Ask Jyotisha lets you ask questions about your chart and explore personalized interpretations of its planetary combinations and timing."),
        item("prediction", "Is my birth chart interpretation a prediction of my future?", "Jyotisha offers a traditional framework for exploring tendencies, opportunities and challenges. Interpretations are not guarantees of future events or substitutes for professional advice.")]]
    ];
    var count = groups.reduce(function (n, g) { return n + g[1].length; }, 0);
    /* Three levels. The section, then four categories of which one is open at a time, then the questions of that category.
       A category is a button followed by its own panel, so a click on a question can never reach the category control. */
    var cats = groups.map(function (g, n) {
      var open = faqState.group === n;
      var body = el("div", { class: "faq-panel faq-cat-panel" + (open ? " open" : ""), id: "faq-cat-panel-" + (n + 1), role: "region", "aria-labelledby": "faq-cat-" + (n + 1), hidden: !open },
        el("div", { class: "faq-inner" }, el("div", { class: "faq-list" }, g[1])));
      var button = el("button", { class: "faq-cat", type: "button", id: "faq-cat-" + (n + 1), "aria-expanded": open ? "true" : "false", "aria-controls": "faq-cat-panel-" + (n + 1),
        onclick: function () { choose(button.getAttribute("aria-expanded") === "true" ? null : n); } },
        el("span", { class: "faq-cat-name", text: g[0] }),
        el("span", { class: "faq-cat-count", text: g[1].length + " questions" }),
        el("span", { class: "faq-chevron", "aria-hidden": "true" }));
      return { button: button, body: body, node: el("div", { class: "faq-group" }, el("h3", { class: "faq-cat-head" }, button), body) };
    });
    function choose(n) {
      faqState.group = n;
      faqState.item = null;
      cats.forEach(function (c, k) {
        var was = c.button.getAttribute("aria-expanded") === "true";
        if (was !== (k === n)) faqFold(c.button, c.body, k === n);
        if (k !== n) [].forEach.call(c.body.querySelectorAll("details[open]"), function (d) { d.open = false; });
      });
    }
    var inner = el("div", { class: "faq-inner" }, cats.map(function (c) { return c.node; }));
    var panel = el("div", { class: "faq-panel" + (faqState.open ? " open" : ""), id: "faq-panel", role: "region", "aria-labelledby": "faq-title", hidden: !faqState.open }, inner);
    function setOpen(open) { faqState.open = open; faqFold(toggle, panel, open); }
    var toggle = el("button", { class: "faq-toggle", type: "button", id: "faq-toggle", "aria-expanded": faqState.open ? "true" : "false", "aria-controls": "faq-panel",
      onclick: function () { setOpen(toggle.getAttribute("aria-expanded") !== "true"); } },
      el("span", { class: "faq-head" },
        el("span", { class: "faq-title", id: "faq-title", role: "heading", "aria-level": "2", text: "Frequently asked questions" }),
        el("span", { class: "faq-sub", text: "Quick answers about using My Janma Patrika." })),
      el("span", { class: "faq-count", id: "faq-count", text: count + " questions" }),
      el("span", { class: "faq-chevron", "aria-hidden": "true" }));
    return el("section", { class: "faq", id: "faq" }, toggle, panel);
  }

  function viewForm() {
    state.deleted = false;
    var f = state.form;
    wakeEngine(false);                               // the engine is woken while the date is being entered, before the city search needs it
    var errorBox = el("div", { class: "notice error", role: "alert", hidden: true });
    var foldBox = el("div", { class: "field", hidden: true });
    var submit = el("button", { class: "btn", type: "submit" }, "Calculate my chart");

    var today = new Date(), pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var todayIso = today.getFullYear() + "-" + pad(today.getMonth() + 1) + "-" + pad(today.getDate());
    var touched = { date: !!f.birth_date, time: !!f.birth_time };
    var dateNote = el("p", { class: "field-note", id: "date-note", hidden: true });
    var timeNote = el("p", { class: "field-note", id: "time-note", hidden: true });
    var readyNote = el("p", { class: "ready-note", id: "ready-note", "aria-live": "polite" });
    var usDates = /^en-US$/i.test(navigator.language || "");
    var dateInput = el("input", { type: "date", id: "bdate", required: true, value: f.birth_date, min: "1201-01-01", max: todayIso,
      "aria-describedby": "date-hint date-note",
      oninput: function (e) { f.birth_date = e.target.value; f.fold = null; foldBox.hidden = true; refresh(); },
      onchange: function (e) { f.birth_date = e.target.value; touched.date = true; refresh(); },
      onblur: function () { touched.date = true; refresh(); } });
    var timeInput = el("input", { type: "time", id: "btime", required: true, step: "60", value: f.birth_time,
      "aria-describedby": "time-hint time-note",
      oninput: function (e) { f.birth_time = e.target.value; f.fold = null; foldBox.hidden = true; refresh(); },
      onchange: function (e) { f.birth_time = e.target.value; touched.time = true; refresh(); },
      onblur: function () { touched.time = true; refresh(); } });

    /* One place decides whether each detail is valid. The button, the notes and the submit handler all read it.
       kind is "missing" for a field not yet filled in, which is never shown in red, or "invalid" for a real mistake. */
    function check() {
      var v = { date: { ok: true }, place: { ok: !!f.place }, time: { ok: true } };
      var d = f.birth_date, bad = dateInput.validity && dateInput.validity.badInput;
      if (bad) v.date = { ok: false, kind: "invalid", msg: "That is not a real calendar date. Please check the day and the month." };
      else if (!d) v.date = { ok: false, kind: "missing", msg: "Please enter the date of birth." };
      else if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) v.date = { ok: false, kind: "invalid", msg: "Please enter the full date of birth, with a four digit year." };
      else {
        var parts = d.split("-").map(Number), real = new Date(Date.UTC(2000, parts[1] - 1, parts[2]));
        real.setUTCFullYear(parts[0]);
        if (real.getUTCMonth() !== parts[1] - 1 || real.getUTCDate() !== parts[2]) v.date = { ok: false, kind: "invalid", msg: "That is not a real calendar date. Please check the day and the month." };
        else if (d > todayIso) v.date = { ok: false, kind: "invalid", msg: "The date of birth is in the future. Please check the date." };
        else if (d < "1201-01-01") v.date = { ok: false, kind: "invalid", msg: "Dates from the year 1201 onward are supported. Please check the year of birth." };
      }
      var t = f.birth_time, badT = timeInput.validity && timeInput.validity.badInput;
      if (badT || (t && !/^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$/.test(t))) v.time = { ok: false, kind: "invalid", msg: "That is not a real clock time. Please check the hour, the minutes and AM or PM." };
      else if (!t && !f.uncertain) v.time = { ok: false, kind: "missing", msg: "Please enter the time of birth, or tick the box below if you are not sure of it." };
      v.all = v.date.ok && v.place.ok && v.time.ok;
      return v;
    }
    function note(box, input, state, show) {
      var on = show && !state.ok;
      box.hidden = !on; box.textContent = on ? state.msg : "";
      box.className = "field-note" + (on && state.kind === "invalid" ? " invalid" : "");
      input.classList.toggle("is-invalid", on && state.kind === "invalid");
      input.classList.toggle("is-valid", state.ok && !!input.value);
      if (on && state.kind === "invalid") input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid");
    }
    var sending = false;
    function refresh() {
      var v = check();
      note(dateNote, dateInput, v.date, touched.date || v.date.kind === "invalid");
      note(timeNote, timeInput, v.time, touched.time || v.time.kind === "invalid");
      if (!sending) submit.disabled = !v.all;
      if (v.all) { errorBox.hidden = true; }                  // every detail is valid. Nothing stale stays on screen
      readyNote.className = "ready-note" + (v.all ? " ready" : "");
      readyNote.textContent = v.all ? "Your details are ready."
        : f.place ? "Enter your birth details to calculate your Janma Patrika."      // the place is confirmed. Its instruction is not repeated
        : "Enter your birth details to calculate your Janma Patrika. Please select your birth location from the suggestions to ensure accurate coordinates and historical time zone.";
      unsureRow.classList.toggle("on", !!f.uncertain);
      uncertainNote.textContent = (f.birth_time ? "Your entry is used as your best estimate. " : "With no time entered, 12:00 noon is used as a stand in. ")
        + "The Lagna, the houses and some divisional chart readings may be less reliable, because they depend on the exact time. Your Janma Rashi and Nakshatra usually do not. After the calculation you will see exactly which parts of your chart change if the time is 5, 15 or 30 minutes off.";
      var ph = document.getElementById("place-hint"); if (ph) ph.hidden = !!f.place || manual.open;
      return v;
    }

    var uncertainNote = el("div", { class: "notice warn", id: "uncertain-note", style: "margin-top:.7rem", hidden: !f.uncertain });
    var unsureRow = el("label", { class: "check unsure", id: "unsure-row" }, el("input", { type: "checkbox", id: "buncertain", checked: !!f.uncertain,
      onchange: function (e) { f.uncertain = e.target.checked; uncertainNote.hidden = !f.uncertain; touched.time = touched.time && !f.uncertain; refresh(); } }), "I am not sure of the exact time");
    var placeSlot = el("div");
    var manual = { open: false };

    function drawPlace() {
      placeSlot.textContent = "";
      if (f.place) {
        var full = placeLabel(f.place), cut = full.indexOf(", ");
        placeSlot.appendChild(el("div", { class: "chosen-place", id: "chosen-place" },
          el("div", { class: "chosen-text" },
            el("span", { class: "confirmed-tag", text: "Location confirmed" }),
            el("div", { class: "chosen-name" }, el("strong", { class: "chosen-city", text: cut > 0 ? full.slice(0, cut) : full }), cut > 0 ? el("span", { class: "chosen-rest", text: full.slice(cut) }) : null),
            el("div", { class: "chosen-detail", id: "chosen-coords", text: "Latitude " + f.place.latitude.toFixed(4) + ", longitude " + f.place.longitude.toFixed(4) }),
            el("div", { class: "chosen-detail", id: "chosen-zone", text: f.place.timezone_id ? "Time zone " + f.place.timezone_id : "The time zone is found from these coordinates when the chart is calculated." })
          ),
          // Change withdraws the confirmation entirely. No coordinates or time zone are kept. The earlier text is selected, so typing replaces it.
          el("button", { class: "btn quiet change-place", type: "button", id: "change-place", text: "Change", onclick: function () { f.place = null; f.fold = null; drawPlace(); refresh(); if (placeSlot.reopen) placeSlot.reopen(); } })
        ));
        return;
      }
      if (manual.open) { placeSlot.appendChild(manualFields()); return; }
      var list = el("ul", { class: "suggestions", id: "place-list", role: "listbox", hidden: true });
      var note = el("p", { class: "place-note", id: "place-note", hidden: true });
      var noteText = el("span");
      note.appendChild(el("span", { class: "pin", "aria-hidden": "true" })); note.appendChild(noteText);
      var loading = el("p", { class: "place-loading", id: "place-loading", role: "status", hidden: true }, el("span", { class: "spinner dark", "aria-hidden": "true" }), "Searching for cities… The first search may take a little longer.");
      var GUIDE = "Please select your birth city from the suggestions below.";
      var SEARCHING = "Searching for cities… The first search may take a little longer.";
      var STARTING = "Getting the city search ready. After a quiet spell this can take up to a minute.";
      var timer = null, seq = 0, active = -1, shownFor = "";
      function options() { return [].slice.call(list.querySelectorAll("button")); }
      function mark(i) {
        var os = options();
        active = os.length ? (i + os.length) % os.length : -1;
        os.forEach(function (o, k) { o.setAttribute("aria-selected", k === active ? "true" : "false"); o.classList.toggle("active", k === active); });
        if (os[active]) { input.setAttribute("aria-activedescendant", os[active].id); os[active].scrollIntoView({ block: "nearest" }); }
      }
      function say(text, asked) {
        noteText.textContent = text; note.hidden = !text;
        note.className = "place-note" + (asked ? " asked" : "");           // calm while typing. Firmer only after Calculate was pressed
        if (asked) note.setAttribute("role", "alert"); else note.removeAttribute("role");
      }
      function choose(p) { seq++; f.place = p; say(""); errorBox.hidden = true; drawPlace(); refresh(); }   // seq++ so no late answer can touch the confirmed place
      function lookup(q, then) {
        var mine = ++seq;
        function setLoading(text) { loading.lastChild.textContent = text; loading.hidden = false; }
        // Which of the two it is, is said. The engine may still be starting, or the search itself is running.
        setLoading(engine.ready ? SEARCHING : STARTING);
        var guard = window.setTimeout(function () {                          // nothing may leave this line showing for ever
          if (mine !== seq) return;
          seq++; loading.hidden = true; say("");
          failed({ kind: "unavailable" });
        }, READY_BUDGET + 2 * LIMITS.quick + 5000);
        function line(text, id) {
          list.textContent = ""; active = -1;
          var li = el("li", { class: "small muted", style: "padding:.6rem .75rem", text: text }); if (id) li.id = id;
          list.appendChild(li); list.hidden = false; return li;
        }
        function failed(err) {
          var li = line(err.kind === "offline" ? "You appear to be offline. Your typing is kept. "
            : err.kind === "busy" ? "Too many searches in a short time. Please wait a minute. "
            : err.kind === "down" ? "The city search is temporarily unavailable. This is a problem on our side. Your typing is kept. "
            : err.kind === "unavailable" ? "The city search did not start in time. Your typing is kept. "
            : "The city search is not available just now. Your typing is kept. ", "place-failed");
          li.appendChild(el("button", { class: "link-btn", type: "button", id: "place-retry", text: "Try again", onclick: function () { lookup(input.value.trim()); } }));
          li.appendChild(document.createTextNode(" You can also use Enter coordinates below."));
        }
        api("/v1/locations/search?prefix=true&limit=8&q=" + encodeURIComponent(q), undefined, true, function () {
          if (mine !== seq) return;
          setLoading(STARTING);
          loading.id = "place-loading";
          if (!document.getElementById("place-waking")) line("Your typing is kept, and the suggestions will appear by themselves.", "place-waking");
        }, function () { return mine === seq; }).then(function (res) {
          window.clearTimeout(guard);
          if (mine !== seq) return;
          loading.hidden = true;
          list.textContent = ""; active = -1; input.removeAttribute("aria-activedescendant");
          shownFor = q.toLowerCase();
          if (!res.candidates.length) {
            list.appendChild(el("li", { class: "small muted", id: "no-place", style: "padding:.6rem .75rem", text: "No city found with that name. Try a nearby larger city, or use Enter coordinates below." }));
            say("");
          }
          res.candidates.forEach(function (p, k) {
            list.appendChild(el("li", { role: "presentation" }, el("button", { type: "button", role: "option", id: "place-opt-" + k, "aria-selected": "false",
              onclick: function () { choose(p); } },
              el("span", { class: "opt-name", text: placeLabel(p) }),
              el("span", { class: "sub", text: p.latitude.toFixed(2) + ", " + p.longitude.toFixed(2) + " · " + p.timezone_id })
            )));
          });
          list.hidden = false; input.setAttribute("aria-expanded", "true");
          if (res.candidates.length && !note.classList.contains("asked")) say(GUIDE);
          if (then) then(res.candidates);
        }).catch(function (err) {
          window.clearTimeout(guard);
          if (mine !== seq || err.kind === "stale") return;
          loading.hidden = true;
          say("");                                                         // the search failed. That is not the reader's mistake
          failed(err);
        });
      }
      var input = el("input", { type: "text", id: "bplace", autocomplete: "off", placeholder: "Type a city, for example Mysuru",
        role: "combobox", "aria-autocomplete": "list", "aria-controls": "place-list", "aria-expanded": "false",
        "aria-describedby": "place-hint place-note", maxlength: "80",
        oninput: function (e) {
          var q = e.target.value.trim();
          window.clearTimeout(timer);
          f.typedPlace = e.target.value;                                   // kept, so a redraw or a failed search never loses it
          errorBox.hidden = true;
          seq++;                                                           // any answer still on its way belongs to older text and is dropped
          if (shownFor && q.toLowerCase().indexOf(shownFor) !== 0) { list.textContent = ""; list.hidden = true; active = -1; shownFor = ""; }   // options for other text can no longer be chosen
          if (q.length < 2) { loading.hidden = true; list.hidden = true; input.setAttribute("aria-expanded", "false"); say(""); return; }
          if (!note.classList.contains("asked")) say(GUIDE);                 // the instruction is there from the first letters, before any result
          timer = window.setTimeout(function () { lookup(q); }, 220);
        },
        onkeydown: function (e) {
          var os = options();
          if (e.key === "ArrowDown" && os.length) { e.preventDefault(); mark(active + 1); }
          else if (e.key === "ArrowUp" && os.length) { e.preventDefault(); mark(active < 0 ? os.length - 1 : active - 1); }
          else if (e.key === "Enter" && !list.hidden && os.length) {
            e.preventDefault();                                              // Enter confirms a suggestion. It never submits unconfirmed text
            if (active < 0) mark(0); else os[active].click();
          } else if (e.key === "Escape") { list.hidden = true; input.setAttribute("aria-expanded", "false"); }
        },
        onblur: function () {
          // Typed, moved on, and nothing confirmed. Say so gently once the reader has had the chance to choose.
          window.setTimeout(function () {
            if (!f.place && input.isConnected && input.value.trim().length >= 2 && document.activeElement !== input && !list.contains(document.activeElement) && !document.getElementById("place-failed") && !document.getElementById("place-waking"))
              say("Please select a location from the suggestions so we can determine its coordinates and timezone.", true);
          }, 250);
        } });
      if (f.typedPlace) { input.value = f.typedPlace; }
      // Calculate was pressed with text typed and nothing selected. Say why, and put the suggestions in front of the reader.
      placeSlot.needsChoice = function () {
        var q = input.value.trim();
        if (q.length < 2) { say("Please type your place of birth, then select it from the suggestions.", true); input.focus(); return; }
        say("Please select a location from the suggestions so we can determine its coordinates and timezone.", true);
        input.focus();
        lookup(q, function (found) { if (found.length) mark(0); });
      };
      placeSlot.reopen = function () { input.focus(); input.select(); var q = input.value.trim(); if (q.length >= 2) { say(GUIDE); lookup(q); } };
      placeSlot.appendChild(input);
      placeSlot.appendChild(note);
      placeSlot.appendChild(loading);
      placeSlot.appendChild(list);
      placeSlot.appendChild(el("button", { class: "link-btn small", type: "button", id: "enter-coordinates", text: "My town is not listed. Enter coordinates.",
        onclick: function () { manual.open = true; drawPlace(); } }));
    }

    function manualFields() {
      var lat = el("input", { type: "number", step: "any", min: "-89.99", max: "89.99", placeholder: "Latitude, for example 12.30", "aria-label": "Latitude" });
      var lon = el("input", { type: "number", step: "any", min: "-180", max: "180", placeholder: "Longitude, for example 76.65", "aria-label": "Longitude" });
      var name = el("input", { type: "text", placeholder: "Name of the place", maxlength: "80", "aria-label": "Place name" });
      return el("div", null,
        name, el("div", { style: "height:.6rem" }),
        el("div", { class: "inline-fields" }, lat, lon),
        el("p", { class: "hint", text: "North and east are positive. South and west are negative. The time zone is found from the coordinates." }),
        el("div", { class: "actions", style: "margin-top:.5rem" },
          el("button", { class: "btn quiet", type: "button", text: "Use these coordinates", onclick: function () {
            var la = parseFloat(lat.value), lo = parseFloat(lon.value);
            if (!(la > -90 && la < 90) || !(lo >= -180 && lo <= 180)) {
              showError("Enter a latitude between -90 and 90 and a longitude between -180 and 180.");
              return;
            }
            errorBox.hidden = true;
            f.place = { label: "", name: name.value.trim() || "Entered coordinates", admin1: "", country_name: "", latitude: la, longitude: lo, timezone_id: null };
            manual.open = false; drawPlace(); refresh();
          } }),
          el("button", { class: "link-btn", type: "button", text: "Search by city instead", onclick: function () { manual.open = false; drawPlace(); } })
        )
      );
    }

    function showError(msg) { errorBox.textContent = msg; errorBox.hidden = false; }

    function showFoldChoice(options) {
      foldBox.textContent = "";
      foldBox.appendChild(el("div", { class: "notice warn" },
        el("h3", { text: "This time happened twice that day" }),
        el("p", { text: "Clocks were set back on this date, so this hour repeated. Which one applies?" }),
        el("div", { class: "actions", style: "margin-top:.5rem" }, options.map(function (o) {
          return el("button", { class: "btn quiet", type: "button",
            text: (o.fold === 0 ? "The first time" : "The second time") + " (UTC" + o.utc_offset + " " + o.abbreviation + ")",
            onclick: function () { f.fold = o.fold; form.requestSubmit(); } });
        }))
      ));
      foldBox.hidden = false;
    }

    var form = el("form", { class: "card", novalidate: true, onsubmit: function (e) {
      e.preventDefault();
      errorBox.hidden = true;
      if (sending) return;                                                   // one calculation for one press
      touched.date = touched.time = true;
      var v = refresh();
      if (!v.date.ok) { dateInput.focus(); return; }
      if (!f.place) {
        if (placeSlot.needsChoice && !manual.open) placeSlot.needsChoice();
        else showError("Please enter the coordinates and press Use these coordinates.");
        return;                                                              // no confirmed place. Nothing is sent to the engine
      }
      if (!v.time.ok) { timeInput.focus(); return; }
      sending = true;
      submit.classList.add("busy");
      submit.disabled = true;
      submit.textContent = "";
      append(submit, [el("span", { class: "spinner", "aria-hidden": "true" }), "Calculating"]);
      state.sampleMode = false;
      calculate().then(function () {
        state.confirmed = false; state.chat = []; state.varga = 1;
        go("confirm");
        trackEvent("chart");           // one event for each chart the visitor asked for and was shown. Reloads and settings changes do not count
      }).catch(function (err) {
        sending = false; submit.classList.remove("busy"); submit.textContent = "Calculate my chart"; refresh();
        if (err.status === 409 && err.detail && err.detail.options) { showFoldChoice(err.detail.options); return; }
        // Each cause has its own words. The details stay in the form, so one more press is all that is needed.
        showError(err.kind === "down" ? "The service is temporarily unavailable, so nothing was calculated. This is a problem on our side. Your details are kept on this page. Please try again in a few minutes."
          : err.kind === "unavailable" ? "The chart engine did not start in time, so nothing was calculated. Your details are kept on this page. Please press Calculate my chart again in a minute."
          : err.kind === "offline" ? "You appear to be offline, so nothing was calculated. Your details are kept on this page. Please reconnect and press Calculate my chart again."
          : err.kind === "busy" ? err.message
          : err.kind === "server" ? "The chart could not be calculated because of a problem on our side. Your details are kept on this page. Please try again."
          : err.message + " Nothing was calculated. Please check the details and try again.");
      });
    } },
      el("div", { class: "field" },
        el("label", { for: "bdate" }, el("span", { class: "step-num", text: "1" }), "Date of birth"),
        dateInput,
        el("p", { class: "hint", id: "date-hint", text: usDates ? "Use the calendar, or type the date as MM/DD/YYYY." : "Use the calendar, or type the day, the month and the four digit year in the order the box shows." }),
        dateNote
      ),
      el("div", { class: "field" },
        el("label", { for: "bplace" }, el("span", { class: "step-num", text: "2" }), "Place of birth"),
        placeSlot,
        el("p", { class: "hint", id: "place-hint", text: "Start typing the city or town where you were born." })
      ),
      el("div", { class: "field" },
        el("label", { for: "btime" }, el("span", { class: "step-num", text: "3" }), "Time of birth"),
        timeInput,
        el("p", { class: "hint", id: "time-hint", text: "Enter the local clock time at your birthplace, as recorded on your birth record. Example: 06:30 AM." }),
        timeNote,
        unsureRow,
        uncertainNote
      ),
      foldBox,
      errorBox,
      readyNote,
      el("div", { class: "actions" }, submit,
        el("button", { class: "btn quiet", type: "button", text: "Back", onclick: function () { state.record ? go("app") : go("landing"); } }))
    );
    drawPlace();
    refresh();

    return el("div", { class: "narrow" },
      el("div", { class: "eyebrow", text: "Step 1 of 3" }),
      el("h2", { text: "Your birth details" }),
      el("p", { class: "muted", text: "Three details are all that is needed. You can correct them at any time. No name, email or phone number is asked for." }),
      form
    );
  }

  /* ---------- birth identity ---------- */

  function termEntry(term) {
    var g = (state.bundle && state.bundle.glossary) || [];
    for (var i = 0; i < g.length; i++) if (g[i].term === term) return g[i];
    return null;
  }
  /* A small "What does this mean?" control. It opens the plain meaning of one term, and where it shows in this chart, right where the reader is. */
  function termHelp(term, host) {
    var entry = termEntry(term);
    if (!entry) return null;
    return el("button", { class: "term-help", type: "button", "data-term": term, "aria-label": "What does " + term + " mean?", "aria-expanded": "false", text: "?",
      onclick: function (e) {
        var btn = e.currentTarget, box = (host || btn.parentNode.parentNode), open = box.querySelector(".term-pop");
        if (open) { open.remove(); btn.setAttribute("aria-expanded", "false"); return; }
        btn.setAttribute("aria-expanded", "true");
        box.appendChild(el("div", { class: "term-pop", role: "note" },
          el("strong", { text: term + ". " }), el("span", { text: entry.plain }),
          el("p", { text: entry.in_your_chart }),
          el("button", { class: "link-btn small", type: "button", text: "More in the glossary", onclick: function () { state.glossTerm = term; go("app", "learn"); } })));
      } });
  }
  function identityTiles(rec) {
    var b = rec.birth_identity;
    function tile(k, v, s, term) {
      return el("div", { class: "tile" }, el("div", { class: "k" }, el("span", { text: k }), term ? termHelp(term) : null), el("div", { class: "v", text: v }), s ? el("div", { class: "s", text: s }) : null);
    }
    // The one birth identity summary. The confirmation step and the Overview both call this, so they cannot drift apart.
    return el("div", { class: "identity-wrap" }, el("div", { class: "identity" },
      tile("Janma Rashi", b.janma_rashi, b.janma_rashi_english + " · Moon sign", "Rashi"),
      tile("Janma Nakshatra", b.janma_nakshatra, "Birth star", "Nakshatra"),
      tile("Pada", String(b.nakshatra_pada), "Quarter of the Nakshatra", "Pada"),
      tile("Nakshatra lord", b.nakshatra_lord, "Lord of the birth star"),
      tile("Lagna", b.lagna, b.lagna_english + " · " + b.lagna_degrees.split("'")[0] + "′", "Lagna")
    ));
  }
  function simpleCards(cards) {
    return el("div", { class: "simple-cards" }, (cards || []).map(function (c) {
      return el("div", { class: "simple-card" + (/example/i.test(c.heading) ? " example" : "") }, el("h4", { text: c.heading }), el("p", { text: c.text }));
    }));
  }
  function disclose(title, open, children, id) {
    return el("details", { class: "disclose", open: !!open, id: id || null }, el("summary", { text: title }), el("div", { class: "disclose-body" }, children));
  }
  function glossaryCard() {
    var g = (state.bundle && state.bundle.glossary) || [];
    return el("div", { class: "card", id: "glossary" },
      el("h3", { text: "Glossary" }),
      el("p", { class: "small", text: "Each word is explained in everyday language first, then in its traditional sense, then by where it shows in your own chart." }),
      g.map(function (x) {
        return el("details", { class: "gloss", "data-term": x.term, open: state.glossTerm === x.term },
          el("summary", null, el("strong", { text: x.term }), el("span", { class: "gloss-plain", text: " " + x.plain })),
          el("p", { class: "small", text: "Traditional meaning. " + x.traditional }),
          el("p", { text: "In your chart. " + x.in_your_chart }),
          el("button", { class: "link-btn small", type: "button", text: "Show me where", onclick: function () { go("app", x.tab); } }));
      }));
  }
  /* Every yoga is read for this chart. What it traditionally means, what it means here, how it may show, what helps or limits it, and when.
     The rule and its conditions sit one level down, for the reader who wants them. All of it comes from the one interpretation of the chart. */
  var YOGA_PARTS = [["What it means for you", "in_life"], ["What strengthens it", "strengthens"], ["What limits it", "limits"], ["When it may become relevant", "timing"]];
  function yogaCard() {
    var y = (state.bundle && state.bundle.interpretation && state.bundle.interpretation.yogas) || { established: [], partial: [], not_evaluated: [], not_established: [], synthesis: [] };
    function part(title, items, cls) {
      return items && items.length ? el("div", { class: "yoga-part " + (cls || "") }, el("h4", { text: title }), items.length === 1 ? el("p", { text: items[0] }) : list(items)) : null;
    }
    return el("div", { class: "card", id: "yoga-card" },
      el("h3", null, el("span", { text: "Yogas in your chart " }), termHelp("Yoga", null)),
      el("p", { class: "small", text: "A yoga is a named combination of planets. The same yoga reads differently from one chart to the next, because it depends on which houses the planets rule for your rising sign, where they sit and how strong they are. Each one below is explained for your chart." }),
      el("div", { class: "yoga-synthesis", id: "yoga-synthesis" }, el("h4", { text: "How they stand together" }), y.synthesis.map(function (t) { return el("p", { text: t }); })),
      y.established.map(function (e, i) {
        var r = e.reasoning;
        return el("details", { class: "gloss yoga", "data-yoga": e.rule_id, "data-tier": e.tier, open: i === 0 },
          el("summary", null, el("strong", { text: e.name }), el("span", { class: "pill " + (e.tier === "well supported" ? "good" : e.tier === "qualified" ? "mid" : "low"), text: e.status })),
          YOGA_PARTS.map(function (p) { return part(p[0], e[p[1]], "yoga-" + p[1]); }),
          el("div", { class: "yoga-part yoga-conclusion" }, el("h4", { text: "In your chart, overall" }), el("p", { class: "takeaway", text: e.conclusion })),
          disclose("Explore the astrological reasoning", false, [
            el("p", { class: "small", text: "Traditional meaning. " + e.traditional }),
            el("p", { class: "small", text: "Why it forms in your chart. " + e.in_chart.join(" ") }),
            el("p", { class: "small", text: "Rule. " + r.rule }),
            list(r.conditions),
            r.roles.length ? el("p", { class: "small", text: "Role for this Lagna. " + r.roles.join(". ") + "." }) : null,
            r.noted.length ? el("p", { class: "small", text: "Noted. " + r.noted.join(". ") + "." }) : null,
            r.disputed ? el("p", { class: "small", text: "Where authorities differ. " + r.disputed }) : null], null));
      }),
      y.partial.length ? disclose("Partly formed (" + y.partial.length + ")", false, list(y.partial.map(function (x) { return x.name + ". " + x.text; })), "yogas-partial") : null,
      y.not_established.length ? disclose("Checked and not formed (" + y.not_established.length + ")", false, el("p", { class: "small", text: y.not_established.join(", ") + "." }), "yogas-absent") : null,
      y.not_evaluated.length ? disclose("Not evaluated (" + y.not_evaluated.length + ")", false, list(y.not_evaluated.map(function (x) { return x.name + ". " + x.text; })), "yogas-skipped") : null,
      el("p", { class: "small muted", id: "yoga-note", text: y.note || "" }));
  }

  /* The whole horoscope in a few sentences, from the same interpretation every other page reads. */
  function sectionsNode(sections) {
    return (sections || []).filter(function (x) { return x.points && x.points.length; }).map(function (x) {
      return el("div", { class: "read-section" }, el("h4", { text: x.heading }), x.points.map(function (t) { return el("p", { text: t }); }));
    });
  }
  function overviewCard() {
    var o = state.bundle && state.bundle.interpretation && state.bundle.interpretation.overview;
    if (!o) return null;
    return el("div", { class: "card", id: "overview-synthesis", style: "margin-top:1.25rem" }, el("h3", { text: o.title }),
      sectionsNode(o.sections),
      el("div", { class: "actions no-print" },
        el("button", { class: "btn quiet", type: "button", text: "See the life areas", onclick: function () { go("app", "areas"); } }),
        el("button", { class: "btn quiet", type: "button", text: "See your yogas", "data-action": "see-yogas", onclick: function () { go("app", "areas"); setTimeout(function () { var y = document.getElementById("yoga-card"); if (y) y.scrollIntoView(); }, 0); } })));
  }
  /* The running periods as a chapter of life, from the same interpretation. The date tables stay below for reference. */
  function chapterCard() {
    var p = state.bundle && state.bundle.interpretation && state.bundle.interpretation.periods;
    if (!p || !p.sections || !p.sections.length) return null;
    return el("div", { class: "card", id: "life-chapter", style: "margin-bottom:1.25rem" }, el("h3", { text: p.title }), sectionsNode(p.sections));
  }

  function birthSummary(rec) {
    var rt = rec.resolved_time;
    return el("dl", { class: "kv" },
      el("dt", { text: "Date" }), el("dd", { text: niceDate(rec.input.birth_date) }),
      el("dt", { text: "Local time" }), el("dd", { text: niceTime(rec.input.birth_time) }),
      el("dt", { text: "Place" }), el("dd", { text: rec.input.place_name || "Entered coordinates" }),
      el("dt", { text: "Coordinates" }), el("dd", { text: Number(rec.input.latitude).toFixed(4) + ", " + Number(rec.input.longitude).toFixed(4) }),
      el("dt", { text: "Time zone" }), el("dd", { text: rt.timezone_id + ", UTC" + rt.utc_offset + " " + rt.zone_abbreviation + (rt.dst_in_effect ? " (daylight saving time)" : "") }),
      el("dt", { text: "Universal time" }), el("dd", { text: rt.utc.replace("T", " ").replace("+00:00", " UTC") })
    );
  }

  function conventions(rec) {
    var c = rec.config;
    return el("dl", { class: "kv" },
      el("dt", { text: "Framework" }), el("dd", { text: "Parashari Jyotisha" }),
      el("dt", { text: "Zodiac" }), el("dd", { text: "Sidereal" }),
      el("dt", { text: "Ayanamsha" }), el("dd", { text: (AYANAMSHA_LABEL[c.ayanamsha] || c.ayanamsha) + ", " + rec.ayanamsha_dms }),
      el("dt", { text: "Rahu and Ketu" }), el("dd", { text: c.node_type === "mean" ? "Mean node" : "True node" }),
      el("dt", { text: "Houses" }), el("dd", { text: "Whole sign, counted from the Lagna" }),
      el("dt", { text: "Dasha" }), el("dd", { text: "Vimshottari, year of " + c.dasha_year_days + " days" }),
      el("dt", { text: "Ephemeris" }), el("dd", { text: "Swiss Ephemeris " + rec.ephemeris.library_version }),
      el("dt", { text: "Julian Day (UT)" }), el("dd", { text: Number(rec.julian_day_ut).toFixed(6) })
    );
  }

  function warningsBox(rec) {
    if (!rec.warnings || !rec.warnings.length) return null;
    return el("div", { class: "notice warn" },
      el("h3", { text: "Worth double checking" }),
      el("ul", null, rec.warnings.map(function (w) { return el("li", { text: w }); }))
    );
  }

  function sensitivityCard() {
    var ts = state.bundle.time_sensitivity;
    if (!ts) return null;
    return el("div", { class: "card", id: "time-sensitivity" },
      el("h3", { text: "If the birth time is approximate" }),
      state.form.uncertain ? el("div", { class: "notice warn", style: "margin-bottom:.8rem", text: (state.form.birth_time ? "You marked the birth time as uncertain." : "You did not enter a birth time, so 12:00 noon was used as a stand in. The Lagna and the houses cannot be relied on.") + " The table shows which parts of this chart would change." }) : null,
      dataTable({ title: "", columns: ts.columns, rows: ts.rows, note: "Each row is a real recalculation at the shifted time." }),
      el("div", { class: "plain-block" }, list(ts.notes)),
      el("div", { class: "grid two", style: "margin-top:1rem" },
        el("div", null, h4("Sensitive to the birth time"), list(ts.sensitive)),
        el("div", null, h4("Not sensitive"), list(ts.not_sensitive))));
  }

  function viewConfirm() {
    var rec = state.record;
    if (!rec) return viewForm();
    return el("div", { class: "confirm-wide stack" },
      el("div", null,
        el("div", { class: "eyebrow", text: "Step 2 of 3" }),
        el("h2", { text: "Verify your birth identity" }),
        el("p", { class: "muted", text: "These values were calculated from the details you entered. Compare them with what your family records say before you continue." })),
      el("div", { class: "card", id: "confirm-identity" }, identityTiles(rec)),
      el("div", { class: "card", id: "confirm-details" }, el("h3", { text: "Birth details as understood" }), birthSummary(rec)),
      warningsBox(rec),
      el("div", { class: "card" }, el("h3", { text: "Calculation settings" }), conventions(rec)),
      sensitivityCard(),
      el("p", { class: "small muted", text: "If a value differs from a family horoscope, the chart is never adjusted to match it. Go back and check the birth time, the place and the time zone shown above, or try another ayanamsha under Settings." }),
      el("div", { class: "actions" },
        el("button", { class: "btn", type: "button", text: "These are correct. Open my chart", onclick: function () { state.confirmed = true; save(); go("app", "dashboard"); } }),
        el("button", { class: "btn secondary", type: "button", text: "Something is incorrect. Edit my birth details", onclick: function () { go("form"); } })
      )
    );
  }

  /* ---------- the Rāśi chart ---------- */

  function kundli(rec, onSelect, vargaNum, source, opts) {
    opts = opts || {};
    var v = vargaNum || 1;
    var bundle = source || state.bundle;
    var varga = bundle.vargas[String(v)];
    var place = varga.placements, houseOf = varga.house_of_sign || {};
    var selected = opts.selected === undefined ? state.selected : opts.selected;
    var byRashi = {};
    points(rec).forEach(function (p) { (byRashi[place[p.name]] = byRashi[place[p.name]] || []).push(p); });
    var names = state.signNames || signNamesFrom(rec);
    var chartName = v === 1 ? "Rāśi chart, the birth chart" : varga.name + " divisional chart, D" + v;
    var grid = el("div", { class: "kundli" + (state.showDeg ? "" : " no-deg") + (state.showHouse ? "" : " no-house"), role: "group", "data-varga": String(v),
      "aria-label": chartName + ". Signs are fixed in place. Select a planet for its details." });
    Object.keys(SIGN_CELLS).forEach(function (num) {
      var pos = SIGN_CELLS[num], n = +num;
      var isLagna = place.Lagna === n, here = byRashi[n] || [];
      var cell = el("div", { class: "sign" + (isLagna ? " lagna" : "") + (here.length > 3 ? " crowded" : ""), style: "grid-row:" + pos[0] + ";grid-column:" + pos[1], "data-rashi": String(n), "data-house": String(houseOf[String(n)] || "") },
        el("div", { class: "sign-head" }, el("span", { class: "sname", text: names[n] || "" }),
          houseOf[String(n)] ? el("span", { class: "hnum", title: "House " + houseOf[String(n)], text: String(houseOf[String(n)]) }) : null),
        el("div", { class: "bodies" }, here.map(function (p) {
          var showRetro = p.retrograde === true && p.name !== "Rahu" && p.name !== "Ketu";
          return el("button", { class: "body-chip" + (p.name === "Lagna" ? " asc" : ""), type: "button", "data-point": p.name,
            "aria-pressed": selected === p.name ? "true" : "false",
            "aria-label": p.name + " in " + (names[n] || "") + (showRetro ? ", retrograde" : ""),
            onclick: function () { onSelect(p.name); } },
            el("span", null, ABBR[p.name] || p.name, showRetro ? el("sup", { text: "R" }) : null),
            v === 1 ? el("span", { class: "deg", text: p.degrees_in_rashi_dms.split("'")[0] + "′" }) : null);
        }))
      );
      grid.appendChild(cell);
    });
    var b = rec.birth_identity, run = bundle.running, rt = rec.resolved_time;
    var hm = /^(\d{2}):(\d{2})/.exec(rec.input.birth_time || "");
    var clock = hm ? ((+hm[1] % 12 === 0 ? 12 : +hm[1] % 12) + "." + hm[2] + (+hm[1] < 12 ? " am" : " pm")) : "";
    grid.appendChild(el("div", { class: "center" },
      el("div", { class: "sub", text: v === 1 ? "Birth chart · D1" : "Divisional chart · D" + v }),
      el("div", { class: "t", text: v === 1 ? "Rāśi" : varga.name }),
      el("div", { class: "c-rule" }),
      el("div", { class: "d", text: niceDate(rec.input.birth_date) + (clock ? ", " + clock : "") }),
      el("div", { class: "d", text: (rec.input.place_name || "") }),
      el("div", { class: "d opt", text: "UTC" + rt.utc_offset + " " + rt.zone_abbreviation }),
      el("div", { class: "c-rule" }),
      el("div", { class: "d k", text: (v === 1 ? "Lagna " : varga.name + " Lagna ") + (names[place.Lagna] || "") + (v === 1 ? " " + b.lagna_degrees.split("'")[0] + "′" : "") }),
      v === 1 ? el("div", { class: "d k", text: "Moon in " + b.janma_rashi + " · " + b.janma_nakshatra + " " + b.nakshatra_pada }) : null,
      v === 1 && run ? el("div", { class: "d opt", text: "Dasha " + run.mahadasha.lord + " · " + run.antardasha.lord }) : null
    ));
    return grid;
  }

  function chartLegend() {
    return el("div", { class: "legend" }, Object.keys(ABBR).map(function (k) { return el("span", null, el("b", { text: ABBR[k] }), " " + k); }));
  }

  function chartToggles(redraw) {
    function box(label, key) {
      return el("label", { class: key === "showDeg" ? "deg-toggle" : "" }, el("input", { type: "checkbox", checked: state[key], onchange: function (e) { state[key] = e.target.checked; redraw(); } }), label);
    }
    return el("div", { class: "toggles" }, box("Degrees", "showDeg"), box("House numbers", "showHouse"),
      el("button", { class: "btn quiet zoom-btn", type: "button", "data-action": "zoom-chart", "aria-pressed": state.zoom ? "true" : "false",
        text: state.zoom ? "Fit chart to screen" : "Enlarge chart", onclick: function () { state.zoom = !state.zoom; redraw(); } }));
  }

  /* ---------- planet profile ---------- */

  function profilePanel(name) {
    var p = state.bundle.profiles && state.bundle.profiles[name];
    if (!p) return el("p", { class: "muted", text: "Select a planet in the chart to see its details." });
    var box = el("div", { class: "profile", id: "profile", "data-profile": name });
    box.appendChild(el("div", { class: "profile-head" },
      el("span", { class: "profile-glyph", "aria-hidden": "true", text: ABBR[name] || name }),
      el("div", null, el("div", { class: "sk", text: name === "Lagna" ? "Lagna" : p.sanskrit + " · " + name }),
        el("div", { class: "en", text: p.summary }))));
    if (p.simple) box.appendChild(simpleCards(p.simple));
    var dl = el("dl", { class: "kv" });
    p.facts.forEach(function (f) { dl.appendChild(el("dt", { text: f[0] })); dl.appendChild(el("dd", { text: f[1] })); });
    var deep = [dl, h4(name === "Lagna" ? "What the Lagna does" : "Its role in your chart"), list(p.role)];
    if (p.timing.length) { deep.push(h4("Dasha periods")); deep.push(list(p.timing)); }
    deep.push(dataTable({ title: "In each divisional chart", columns: p.vargas.columns, rows: p.vargas.rows,
      note: "D1 is the birth chart. Every other row is a division of it, not a separate chart of another moment." }));
    box.appendChild(disclose("Explore the traditional interpretation", window.innerWidth >= 900, deep, "profile-deep"));
    if (p.areas.length) {
      box.appendChild(h4("Areas of life it bears on"));
      box.appendChild(el("div", { class: "chips" }, p.areas.map(function (a) {
        return el("button", { class: "chip", type: "button", title: a.why, text: a.label, onclick: function () { openArea(a.key); } });
      })));
    }
    if (name !== "Lagna") {
      box.appendChild(el("div", { class: "actions no-print" }, el("button", { class: "btn quiet", type: "button", text: "Ask about " + name,
        onclick: function () { askAbout("Why is " + name + " important in my chart?"); } })));
    }
    return box;
  }

  function planetTable(rec, onPick) {
    var cols = ["Planet", "Sign", "Degree", "Nakshatra", "Pada", "Star lord", "House", "Motion", "Dignity", "Rules houses", "Notes"];
    var facts = state.bundle.analysis.planets;
    return el("div", { class: "table-scroll" }, el("table", { class: "data wide planets" },
      el("thead", null, el("tr", null, cols.map(function (c) { return el("th", { scope: "col", text: c }); }))),
      el("tbody", null, points(rec).map(function (p) {
        var motion = p.name === "Lagna" ? el("span", { class: "muted", text: "–" })
          : (p.name === "Rahu" || p.name === "Ketu") ? el("span", { class: "tag", text: "Retrograde, always" })
          : p.retrograde ? el("span", { class: "tag retro", text: "Retrograde" }) : el("span", { class: "tag", text: "Direct" });
        return el("tr", { class: "clickable", "data-point": p.name, "aria-selected": state.selected === p.name ? "true" : "false", onclick: function () { onPick(p.name); } },
          el("td", { class: "name", "data-label": "Planet" }, el("button", { class: "row-btn", type: "button", text: p.name, "aria-label": "Details for " + p.name })),
          el("td", { "data-label": "Sign", text: p.rashi }),
          el("td", { "data-label": "Degree", text: p.degrees_in_rashi_dms }),
          el("td", { "data-label": "Nakshatra", text: p.nakshatra }),
          el("td", { "data-label": "Pada", text: String(p.pada) }),
          el("td", { "data-label": "Star lord", text: p.nakshatra_lord }),
          el("td", { "data-label": "House", text: String(p.house) }),
          el("td", { "data-label": "Motion" }, motion),
          el("td", { "data-label": "Dignity", text: facts[p.name] ? facts[p.name].dignity.status : "–" }),
          el("td", { "data-label": "Rules houses", text: facts[p.name] && facts[p.name].owns_houses ? facts[p.name].owns_houses.join(", ") : "–" }),
          el("td", { "data-label": "Notes", text: facts[p.name] ? planetNotes(facts[p.name]) : "–" })
        );
      }))
    ));
  }

  function planetNotes(f) {
    var n = [];
    if (f.combust && f.combust.is_combust) n.push("Combust");
    if (f.vargottama) n.push("Vargottama");
    if (f.roles && f.roles.indexOf("yogakaraka") >= 0) n.push("Yogakaraka");
    if (f.conjunct && f.conjunct.length) n.push("With " + f.conjunct.join(", "));
    return n.length ? n.join(". ") : "–";
  }

  var GLOSSARY = [
    ["Rāśi (sign)", "One of twelve equal 30 degree divisions of the zodiac. Jyotisha uses the sidereal zodiac, which is measured against the fixed stars."],
    ["Rāśi chart", "The birth chart, also called D1. It shows the sign each planet occupied at birth. In the fixed sign layout used here every sign keeps its box and the planets move. Other regional layouts draw the same positions differently."],
    ["Janma Rashi", "The sign the Moon occupied at birth. In Indian tradition this is what most people mean by their Rashi."],
    ["Nakshatra and Pada", "The zodiac is also divided into 27 Nakshatras of 13 degrees 20 minutes each. Every Nakshatra has four quarters called Padas. Your Janma Nakshatra is the one the Moon occupied at birth."],
    ["Lagna (Ascendant)", "The sign rising on the eastern horizon at the moment and place of birth. It changes roughly every two hours, which is why the birth time matters."],
    ["House", "The Lagna sign is the first house, the next sign is the second house, and so on through twelve. This is the whole sign method."],
    ["Divisional chart (Varga)", "A finer division of each sign, used to study one subject more closely. The Navamsa (D9) divides each sign into nine parts. A divisional chart is derived from the birth chart and is not a chart of another moment."],
    ["Retrograde", "Seen from Earth, a planet sometimes appears to move backward against the stars. The Sun and Moon are never retrograde."],
    ["Rahu and Ketu", "The two points where the Moon's path crosses the Sun's path. They are always exactly opposite each other."],
    ["Dignity", "How well placed a planet is in its sign. Exaltation and own sign are strong. Debilitation is weak. Friend's, neutral and enemy's sign come from the natural relationship between the planet and the lord of the sign."],
    ["Combust", "A planet very close to the Sun in longitude. It is associated with weakened. The distance allowed differs by planet."],
    ["Vargottama", "A planet in the same sign in both the Rāśi chart and the Navamsa. This is associated with added strength."],
    ["Dasha", "A planetary period. In the Vimshottari system the nine planets rule periods that total 120 years, starting from the lord of the birth star."],
    ["Ayanamsha", "The angle between the tropical zodiac and the sidereal zodiac. Schools use slightly different values. This application defaults to Lahiri."]
  ];
  function glossary() {
    return el("div", null, GLOSSARY.map(function (g) {
      return el("details", { class: "gloss" }, el("summary", { text: g[0] }), el("p", { text: g[1] }));
    }));
  }

  /* ---------- overview ---------- */

  function loadAreas() {
    if (state.areas || state.areasBusy || !state.lastBody) return;
    state.areasBusy = true;
    post("/v1/areas").then(function (r) { state.areas = r.areas; })
      .catch(function (err) { state.areasError = err.message; })
      .then(function () { state.areasBusy = false; if (state.view === "app" && (state.tab === "dashboard" || state.tab === "areas")) render(); });
  }

  function openArea(key) {
    // The life areas are listed once, by the server. A short engine name is turned into its canonical id here.
    (state.areas || []).forEach(function (a) { if (a.key === key) key = a.id; });
    state.areaKey = key; go("app", "areas");
    var target = document.getElementById("area-reading");            // on a phone the reading sits below the grid
    if (target && window.innerWidth < 900) target.scrollIntoView({ block: "start" });
  }

  function areasLegend(id) {
    return el("p", { class: "small muted areas-legend", id: id, text: "Overall indication reflects your complete birth chart. Current period influence shows which areas are receiving greater attention from your ongoing planetary periods. An area with no second label is not especially emphasized now." });
  }
  function areaGrid(compact) {
    if (state.areasError && !state.areas) return el("div", { class: "notice error", text: state.areasError });
    if (!state.areas) return el("p", { class: "muted", text: "Reading the sixteen areas from your chart" });
    return el("div", { class: "area-grid", id: "area-grid" }, state.areas.map(function (a) {
      return el("button", { class: "area-card", type: "button", "data-area": a.id, title: a.definition, "aria-pressed": !compact && state.areaKey === a.id ? "true" : "false",
        onclick: function () { openArea(a.id); } },
        el("span", { class: "n", text: a.label }),
        el("span", { class: "h", text: a.houses.length ? a.houses.join(", ") + " house" + (a.houses.length > 1 ? "s" : "") + " · " + a.lords.join(", ")
          : "Dasha periods · " + a.lords.join(", ") }),
        // Two separate statements. The first is the chart overall. The second appears only when the running periods have a direct link to the area.
        el("span", { class: "r" }, ratingPill(a.rating),
          a.now && a.now.level === "prominent" ? el("span", { class: "pill now", "data-now": "prominent", title: a.now.why, text: "Prominent now" })
          : a.now && a.now.level === "some" ? el("span", { class: "pill some", "data-now": "some", title: a.now.why, text: "Some influence now" }) : null));
    }));
  }

  function runningCard() {
    var r = state.bundle.running;
    if (!r) return el("div", { class: "card" }, el("h3", { text: "Current periods" }), el("p", { class: "small muted", text: "Today falls outside the 120 year cycle calculated for this chart." }));
    function row(k, x) { return [el("dt", { text: k }), el("dd", { text: x.lord + ", until " + fmtDay(x.end) })]; }
    return el("div", { class: "card", id: "running-card" },
      el("h3", { text: "Current periods" }),
      el("dl", { class: "kv" }, row("Mahadasha", r.mahadasha), row("Antardasha", r.antardasha), row("Pratyantardasha", r.pratyantardasha)),
      el("div", { class: "actions", style: "margin-top:1rem" },
        el("button", { class: "btn quiet", type: "button", text: "Open the Dasha timeline", onclick: function () { go("app", "dasha"); } })));
  }

  function tabDashboard(rec) {
    loadAreas();
    return [
      el("div", { class: "section-title" }, el("h2", { text: state.sampleMode ? "Sample Janma Patrika" : "Your Janma Patrika" }),
        el("span", { class: "muted small", text: niceDate(rec.input.birth_date) + " · " + (rec.input.place_name || "") })),
      el("div", { class: "card", id: "identity-card" }, identityTiles(rec)),
      overviewCard(),
      el("div", { class: "grid two", style: "margin-top:1.25rem" },
        el("div", { class: "card" },
          el("div", { class: "kundli-wrap" }, kundli(rec, function (n) { state.selected = n; go("app", "kundli"); }, 1, null, { selected: null })),
          el("div", { class: "actions", style: "justify-content:center" },
            el("button", { class: "btn", type: "button", text: "Open the birth chart", onclick: function () { go("app", "kundli"); } }),
            viewDownloads("btn quiet"))
        ),
        el("div", { class: "stack" },
          runningCard(),
          el("div", { class: "card" }, el("h3", { text: "Birth details" }), birthSummary(rec),
            el("div", { class: "actions", style: "margin-top:1rem" },
              el("button", { class: "btn quiet", type: "button", text: "Edit birth details", onclick: function () { go("form"); } })))
        )
      ),
      el("div", { class: "section-title", style: "margin-top:2rem" }, el("h2", { text: "Sixteen areas of life" }),
        el("span", { class: "muted small", text: "Each is read from its houses, their lords and the planets involved." })),
      areasLegend("areas-legend-overview"),
      el("div", { id: "explore-card" }, areaGrid(true)),
      warningsBox(rec) ? el("div", { style: "margin-top:1.25rem" }, warningsBox(rec)) : null
    ];
  }

  /* ---------- birth chart tab ---------- */

  function tabKundli(rec) {
    var holder = el("div");
    var order = [1, 9, 2, 3, 4, 7, 10, 12, 16, 20, 24, 30, 60];
    function vname(n) { return n === 1 ? "Rāśi" : state.bundle.vargas[String(n)].name; }
    function draw() {
      holder.textContent = "";
      var v = state.bundle.vargas[String(state.varga)], names = state.signNames || {};
      var chips = el("div", { class: "chips scroll", role: "group", "aria-label": "Chart" }, order.map(function (n) {
        return el("button", { class: "chip", type: "button", "data-varga": String(n), "aria-pressed": state.varga === n ? "true" : "false",
          text: vname(n) + " (D" + n + ")", onclick: function () { state.varga = n; draw(); } });
      }));
      var banner = state.varga === 1 ? null : el("div", { class: "varga-banner", role: "note", id: "varga-banner" },
        el("span", null, el("strong", { text: v.name + " (D" + state.varga + ")" }), " is a divisional chart. It is derived from your birth chart and is not your Rāśi chart."),
        el("button", { class: "btn quiet", type: "button", text: "Back to the Rāśi chart", onclick: function () { state.varga = 1; draw(); } }));
      var sel = state.selected;
      var inVarga = state.varga !== 1 && sel ? el("p", { class: "small", style: "margin:0 0 1rem", id: "varga-line",
        text: "In the " + v.name + " (D" + state.varga + ") " + sel + " is in " + (names[v.placements[sel]] || "sign " + v.placements[sel]) + ", house " + v.house_of_sign[String(v.placements[sel])] + " of that chart." }) : null;
      append(holder, [
        el("div", { class: "card no-print", style: "margin-bottom:1.25rem" }, chips),
        banner,
        el("div", { class: "grid two top" },
          el("div", { class: "card chart-card" },
            el("div", { class: "kundli-wrap" + (state.zoom ? " zoomed" : ""), id: "main-chart" }, kundli(rec, function (n) { state.selected = n; draw(); }, state.varga)),
            chartToggles(draw), chartLegend(),
            el("p", { class: "small muted", style: "text-align:center;margin:.75rem 0 0", text: "The tinted box with the corner mark is the Lagna. The small number in each box is its house. R marks a retrograde planet." }),
            el("div", { class: "actions no-print", style: "justify-content:center" }, viewDownloads("btn", state.varga === 1 ? null : "single")),
            el("p", { class: "small muted no-print", style: "text-align:center;margin:.5rem 0 0", text: "All three PDF reports are in the Downloads tab." }),
            null
          ),
          el("div", { class: "stack" },
            el("div", { class: "card", "aria-live": "polite" }, inVarga, profilePanel(sel)),
            el("div", { class: "card", id: "varga-info" },
              el("h3", { text: state.varga === 1 ? "Rāśi chart (D1)" : v.name + " (D" + state.varga + ")" }),
              el("p", { class: "small", text: "Used for. " + v.area + "." }),
              el("p", { class: "small muted", text: "How it is calculated. " + v.method }),
              v.birth_time_warning ? el("div", { class: "notice warn small", text: v.birth_time_warning }) : null,
              el("p", { class: "small muted", style: "margin:.8rem 0 0", text: "Meena is always the top left box and the signs run clockwise. This fixed sign layout is one of several traditional ways to draw the same positions. The layout does not change any calculation." }))
          )
        ),
        el("div", { class: "card", style: "margin-top:1.25rem" }, el("h3", { text: "All positions in the Rāśi chart" }),
          planetTable(rec, function (n) { state.selected = n; draw(); var t = document.getElementById("profile"); if (t) t.scrollIntoView({ behavior: "smooth", block: "center" }); }))
      ]);
    }
    draw();
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Birth Chart" }), el("span", { class: "muted small", text: "Select any planet for its full details." })),
      holder
    ];
  }

  function tabPlanets(rec) {
    var holder = el("div");
    function draw() {
      holder.textContent = "";
      append(holder, [
        el("div", { class: "planet-cards", id: "planet-cards" }, Object.keys(state.bundle.profiles).map(function (n) {
          var pr = state.bundle.profiles[n];
          return el("details", { class: "card planet-card", "data-planet": n },
            el("summary", null, el("span", { class: "profile-glyph", "aria-hidden": "true", text: ABBR[n] || n }),
              el("span", null, el("strong", { text: n === "Lagna" ? "Lagna" : n + " · " + pr.sanskrit }), el("span", { class: "small muted", text: pr.summary }))),
            simpleCards(pr.simple),
            disclose("Explore the traditional interpretation", false, el("dl", { class: "kv" }, pr.facts.map(function (f) { return [el("dt", { text: f[0] }), el("dd", { text: f[1] })]; }))));
        })),
        el("div", { class: "card planets-table-card" }, planetTable(rec, function (n) { state.selected = n; draw(); var t = document.getElementById("profile"); if (t) t.scrollIntoView({ behavior: "smooth", block: "start" }); })),
        el("div", { class: "card planets-table-card", "aria-live": "polite" }, profilePanel(state.selected)),
        el("div", { class: "card" }, el("h3", { text: "Terms used on this page" }), glossary(),
          el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Open the full glossary", onclick: function () { go("app", "learn"); } })))
      ]);
    }
    draw();
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Planets" }),
        el("span", { class: "muted small", text: "Sidereal positions, " + (AYANAMSHA_LABEL[rec.config.ayanamsha] || rec.config.ayanamsha) + ". Select a row for the full profile." })),
      holder
    ];
  }

  /* ---------- Dasha ---------- */

  function stamp(iso) {
    var d = new Date(iso);
    if (isNaN(d)) return iso;
    return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" }) + ", " +
      d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "UTC" }) + " UTC";
  }

  function tabDasha(rec) {
    var b = state.bundle, d = b.dasha, r = b.running, now = new Date(b.as_of), birth = new Date(d.birth);
    var bal = d.balance_at_birth.as_years_months_days;
    var mds = d.mahadashas.filter(function (m) { return new Date(m.end) > birth; });
    function isNow(x) { return new Date(x.start) <= now && now < new Date(x.end); }
    function status(x) { return new Date(x.end) <= now ? "Past" : isNow(x) ? "Now" : "Ahead"; }
    if (!state.dsel) {
      var mi = 0, ai = null;
      mds.forEach(function (m, i) { if (isNow(m)) { mi = i; m.antardashas.forEach(function (a, j) { if (isNow(a)) ai = j; }); } });
      state.dsel = { md: mi, ad: ai };
    }
    var holder = el("div");

    function draw() {
      holder.textContent = "";
      var md = mds[state.dsel.md], ad = state.dsel.ad === null ? null : md.antardashas[state.dsel.ad];
      var total = new Date(mds[mds.length - 1].end) - birth;
      var bar = el("div", { class: "timeline", role: "group", "aria-label": "Mahadasha timeline from birth. Select a period." }, mds.map(function (m, i) {
        var s = Math.max(new Date(m.start), birth), w = (new Date(m.end) - s) / total * 100;
        return el("button", { class: "seg " + (status(m) === "Past" ? "past" : status(m) === "Now" ? "current" : "") + (w > 7 ? "" : " narrow"), type: "button", style: "flex:0 0 " + w.toFixed(3) + "%",
          "data-lord": m.lord, "aria-pressed": state.dsel.md === i ? "true" : "false",
          "aria-label": m.lord + " Mahadasha, " + fmtDay(m.start) + " to " + fmtDay(m.end) + (status(m) === "Now" ? ", current" : ""),
          onclick: function () { state.dsel = { md: i, ad: null }; draw(); } },
          el("span", { class: "lord-full", text: m.lord }), el("span", { class: "lord-short", text: m.lord.slice(0, 2) }),
          el("small", { text: new Date(m.start < d.birth ? d.birth : m.start).getUTCFullYear() + "–" + new Date(m.end).getUTCFullYear() }));
      }));
      var adRows = md.antardashas.filter(function (a) { return new Date(a.end) > birth; });
      var adTable = dataTable({ title: "", columns: ["Antardasha", "From", "To", "Status"],
        rows: adRows.map(function (a) { return [md.lord + " · " + a.lord, fmtDay(a.start), fmtDay(a.end), status(a)]; }),
        note: "Select a row to see why that period is read as it is, and its Pratyantardashas." },
        { onRow: function (tr, row, i) {
          var idx = md.antardashas.indexOf(adRows[i]);
          tr.className += " clickable"; tr.setAttribute("data-ad", adRows[i].lord);
          tr.setAttribute("aria-selected", state.dsel.ad === idx ? "true" : "false");
          tr.tabIndex = 0;
          function pick() { state.dsel = { md: state.dsel.md, ad: idx }; draw(); }
          tr.addEventListener("click", pick);
          tr.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } });
        } });
      var pdCard = ad ? el("div", { class: "card", id: "pd-card" },
        el("h3", { text: "Pratyantardashas in " + md.lord + " · " + ad.lord }),
        dataTable({ title: "", columns: ["Pratyantardasha", "From", "To", "Status"],
          rows: ad.pratyantardashas.filter(function (p) { return new Date(p.end) > birth; }).map(function (p) { return [p.lord, stamp(p.start), stamp(p.end), status(p)]; }), note: "" })) : null;
      var periodSlot = el("div", { class: "card period", id: "period-card", "aria-live": "polite" });
      var key = md.lord + "|" + (ad ? ad.lord : "") + "|" + md.start;
      function fillPeriod(p) {
        periodSlot.textContent = "";
        append(periodSlot, [
          el("div", { class: "msg-head" }, el("strong", { text: p.title }), el("span", { class: "pill " + (p.status === "Current" ? "now" : ""), text: p.status })),
          el("p", { class: "muted", style: "margin:.3rem 0 0", text: p.dates + " · age " + p.age_from + " to " + p.age_to }),
          p.blocks.map(function (blk) { return [h4(blk.heading), list(blk.points)]; }),
          p.tables.map(function (t) { return dataTable(t); }),
          el("div", { class: "plain-block limits" }, el("h3", { text: "What this does not tell you" }), list(p.limits)),
          el("div", { class: "actions no-print" }, el("button", { class: "btn quiet", type: "button", text: "Ask about this period",
            onclick: function () { askAbout("What does my " + md.lord + " Mahadasha indicate?"); } }))
        ]);
      }
      if (state.periods[key]) fillPeriod(state.periods[key]);
      else {
        periodSlot.appendChild(el("p", { class: "muted", text: "Reading this period from your chart" }));
        post("/v1/period", { mahadasha: md.lord, antardasha: ad ? ad.lord : null }).then(function (p) {
          state.periods[key] = p;
          if (periodSlot.isConnected) fillPeriod(p);
        }).catch(function (err) { periodSlot.textContent = ""; periodSlot.appendChild(el("div", { class: "notice error", text: err.message })); });
      }
      append(holder, [
        el("div", { class: "card" },
          el("h3", { text: "Mahadasha timeline" }),
          bar,
          el("div", { class: "timeline-ends" }, el("span", { text: "Birth, " + fmtDay(d.birth) }), el("span", { text: fmtDay(mds[mds.length - 1].end) })),
          el("p", { class: "small muted", style: "margin:.8rem 0 0", text: "The tinted segment is the current Mahadasha. Select any segment to open its Antardashas." })),
        el("div", { class: "grid two top", style: "margin-top:1.25rem" },
          el("div", { class: "card", id: "ad-card" }, el("h3", { text: "Antardashas in " + md.lord + " Mahadasha" }),
            el("p", { class: "small muted", text: fmtDay(md.start < d.birth ? d.birth : md.start) + " to " + fmtDay(md.end) + " · " + md.years + " year period" }), adTable),
          el("div", { class: "stack" }, periodSlot)),
        pdCard ? el("div", { style: "margin-top:1.25rem" }, pdCard) : null
      ]);
    }
    draw();
    var t = b.transits;
    function nowTile(k, x) {
      return el("div", { class: "tile" }, el("div", { class: "k", text: k }), el("div", { class: "v", text: x.lord }),
        el("div", { class: "s", text: stamp(x.start) }), el("div", { class: "s", text: "to " + stamp(x.end) }));
    }
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Vimshottari Dasha" }),
        el("span", { class: "muted small", text: "Year of " + d.year_days + " days. Dates are calculated boundaries, not events." })),
      chapterCard(),
      (state.bundle.dasha_simple ? el("div", { class: "card", id: "dasha-simple", style: "margin-bottom:1.25rem" },
        disclose("Explain this simply", true, simpleCards(state.bundle.dasha_simple.cards.map(function (c) { return { heading: c.heading, text: c.text }; })), "dasha-explain")) : null),
      r ? el("div", { class: "card", id: "now-card" }, el("div", { class: "kind-label", text: "Running now" }),
        el("div", { class: "identity" }, nowTile("Mahadasha", r.mahadasha), nowTile("Antardasha", r.antardasha), nowTile("Pratyantardasha", r.pratyantardasha)))
        : el("div", { class: "card" }, el("p", { class: "muted", text: "Today falls outside the 120 year cycle calculated for this chart." })),
      el("div", { style: "margin-top:1.25rem" }, holder),
      el("div", { class: "grid two", style: "margin-top:1.25rem" },
        el("div", { class: "card" }, el("h3", { text: "At birth" }),
          el("dl", { class: "kv" },
            el("dt", { text: "Birth star" }), el("dd", { text: d.birth_nakshatra }),
            el("dt", { text: "First Mahadasha" }), el("dd", { text: d.starting_lord }),
            el("dt", { text: "Balance at birth" }), el("dd", { text: bal[0] + " years, " + bal[1] + " months, " + bal[2] + " days" })),
          el("p", { class: "small muted", style: "margin-top:.75rem", text: "The first period belongs to the lord of the Moon's Nakshatra. The balance is the share of that Nakshatra the Moon had yet to cross." })),
        el("div", { class: "card" }, el("h3", { text: "Transits today" }),
          el("dl", { class: "kv" }, ["Saturn", "Jupiter", "Rahu", "Ketu"].map(function (n) {
            var x = t.positions[n];
            return [el("dt", { text: n }), el("dd", { text: x.sign + ", " + ordinal(x.house_from_moon) + " from the Moon, " + ordinal(x.house_from_lagna) + " from the Lagna" })];
          }), el("dt", { text: "Sade Sati" }), el("dd", { text: t.sade_sati.active ? "Active, " + t.sade_sati.phase : "Not active" })),
          t.ingresses.length ? el("p", { class: "small muted", style: "margin:.8rem 0 0", text: "Next sign change. " + t.ingresses[0].planet + " enters " + t.ingresses[0].enters + " on " + fmtDay(t.ingresses[0].at) + "." }) : null))
    ];
  }

  /* ---------- readings ---------- */

  function readingNode(a, opts) {
    opts = opts || {};
    var box = el("div", { class: opts.cls || "msg bot" });
    box.appendChild(el("div", { class: "msg-head" }, el("strong", { text: a.title }), ratingPill(a.rating)));
    box.appendChild(el("p", { class: "direct", text: a.direct_answer }));
    var blocks = (a.plain_answer && a.plain_answer.length) ? a.plain_answer
      : (a.sections || []).map(function (sec) { return { heading: sec.title, points: sec.items }; });
    var tables = (a.tables || []).slice(), placed = false;
    blocks.forEach(function (blk) {
      var limits = /cannot tell you|cannot conclude|does not tell/i.test(blk.heading);
      box.appendChild(el("div", { class: "plain-block" + (limits ? " limits" : "") }, el("h3", { text: blk.heading }),
        blk.kind ? el("div", { class: "kind-label evidence-kind", text: blk.kind }) : null,     // chart fact, traditional reading or limits
        blk.points.length === 1 ? el("p", { text: blk.points[0] }) : list(blk.points)));
      if (!placed && blk.heading === "In your chart") { tables.forEach(function (t) { box.appendChild(dataTable(t)); }); placed = true; }
    });
    if (a.reasoning && a.reasoning.length) {
      box.appendChild(reasoningNode(a.reasoning, tables));
      tables = [];
    }
    if (a.principles_behind) box.appendChild(principlesNode(a.principles_behind));
    if (!placed) tables.forEach(function (t) { box.appendChild(dataTable(t)); });
    if (a.windows && a.windows.length) {
      box.appendChild(dataTable({ title: "Dasha periods tied to this area", columns: ["Period", "From", "To", "Age", "Strength", "Status"],
        rows: a.windows.map(function (w) {
          return [w.mahadasha + " · " + w.antardasha, fmtDay(w.start), fmtDay(w.end), w.age_from + " to " + w.age_to, w.strength, w.status === "now" ? "Now" : w.status === "past" ? "Past" : "Ahead"];
        }), note: "Period shows Mahadasha and Antardasha. Stronger means both lords are tied to this area. These are periods of emphasis, not dated events." }));
    }
    if (a.topic === "health") box.appendChild(el("p", { class: "small muted answer-note", text: "This is not medical advice and nothing here diagnoses a condition. Please see a doctor for any health concern." }));
    if (a.topic === "wealth") box.appendChild(el("p", { class: "small muted answer-note", text: "This is not financial or investment advice." }));
    return box;
  }

  /* The optional technical layer of a life area. One disclosure, up to six parts, nothing empty. */
  function reasoningNode(parts, tables) {
    return disclose("Explore the traditional reasoning", false, [
      (parts || []).filter(function (x) { return x.points && x.points.length; }).map(function (x) {
        return el("div", { class: "plain-block reasoning-part" }, el("h4", { text: x.heading }), x.points.length === 1 ? el("p", { text: x.points[0] }) : list(x.points));
      }),
      (tables || []).map(function (t) { return dataTable(t); })], "area-reasoning");
  }

  /* Only the principles this one reading applied. A source is shown only when it has been verified. Where they stand as a whole is said once, on the Methodology page. */
  function principlesNode(pb) {
    if (!pb || !pb.principles || !pb.principles.length) return null;
    return disclose("Traditional principles behind this reading", false, [
      el("ul", { class: "principle-list" }, pb.principles.map(function (p) {
        return el("li", { "data-principle": p.id },
          el("strong", { text: p.title + ". " }), el("span", { text: p.statement }),
          p.in_your_chart ? el("div", { class: "small", text: "In your chart. " + p.in_your_chart }) : null,
          el("div", { class: "small muted", text: "Applies when. " + p.conditions + " Limits. " + p.exceptions }),
          p.citation ? el("div", { class: "small source-ok", "data-status": "verified", text: "Source. " + p.citation }) : null);
      })),
      el("p", { class: "small", text: pb.derivation }),
      pb.not_applied && pb.not_applied.length ? el("p", { class: "small muted", text: "Not applied. " + pb.not_applied.join(" ") }) : null,
      pb.time_note ? el("p", { class: "small muted", text: pb.time_note }) : null,
      ], "area-principles");
  }

  var AREA_PARTS = [["What your chart says", "interpretation"], ["Your strengths here", "strengths"], ["What may take effort", "challenges"],
    ["In everyday life", "everyday"], ["Timing", "timing"]];
  function tabAreas() {
    loadAreas();
    var slot = el("div", { id: "area-reading", "aria-live": "polite" });
    var key = state.areaKey;
    function fill(a) {
      slot.textContent = "";
      if (a.topic === "timing") {                       // the integrative area has its own shape. Periods, emphasis, boundaries
        var tnode = readingNode(a, { cls: "card reading" });
        tnode.insertBefore(el("p", { class: "small", id: "area-simple", text: (a.simple && a.simple.what || "") + " " + (a.simple && a.simple.why_houses || "") }), tnode.children[1] || null);
        tnode.appendChild(el("div", { class: "actions no-print" }, el("button", { class: "btn quiet", type: "button", text: "Open the Dasha timeline", onclick: function () { go("app", "dasha"); } })));
        slot.appendChild(tnode);
        return;
      }
      var m = a.main || {};
      var node = el("div", { class: "card reading" },
        el("div", { class: "msg-head" }, el("strong", { text: a.title }), ratingPill(a.rating)),
        el("div", { class: "level", id: "area-main" },
          el("h3", { text: "What this area represents" }), el("p", { id: "area-represents", text: m.represents || "" }),
          AREA_PARTS.map(function (p) {
            var items = m[p[1]] || [];
            if (!items.length) return null;                 /* a part with nothing to say is left out, never padded */
            return [el("h3", { text: p[0] }), el("div", { id: "area-" + p[1], class: "area-part" }, items.map(function (t) { return el("p", { text: t }); }))];
          }),
          el("h3", { text: "Overall assessment" }), el("p", { class: "takeaway direct", id: "area-takeaway", text: m.takeaway || "" })),
        reasoningNode(a.reasoning, []),
        principlesNode(a.principles_behind));
      node.appendChild(el("div", { class: "actions no-print" },
        el("button", { class: "btn quiet", type: "button", "data-action": "ask-area", text: "Ask Jyotisha about this area", onclick: function () { askAbout("Tell me about " + a.title, key); } }),
        el("button", { class: "btn quiet", type: "button", text: "Print", onclick: function () { window.print(); } })));
      slot.appendChild(node);
    }
    if (key) {
      if (state.areaCache[key]) fill(state.areaCache[key]);
      else {
        slot.appendChild(el("div", { class: "card" }, el("p", { class: "muted", style: "margin:0", text: "Reading this area from your chart" })));
        post("/v1/area", { area: key }).then(function (a) { state.areaCache[key] = a; if (slot.isConnected && state.areaKey === key) fill(a); })
          .catch(function (err) { slot.textContent = ""; slot.appendChild(el("div", { class: "notice error", text: err.message })); });
      }
    } else {
      slot.appendChild(el("div", { class: "card" }, el("p", { class: "muted", style: "margin:0", text: "Select an area to open its reading. Each one says what the area covers, what your chart says about it for you, and what to take from it. The astrological reasoning is available underneath for anyone who wants it." })));
    }
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Life Areas" }),
        el("span", { class: "muted small", text: "Sixteen areas, each read from your own chart." })),
      areasLegend("areas-legend"),
      el("div", { class: "no-print" }, areaGrid(false)),
      el("div", { style: "margin-top:1.25rem" }, slot),
      el("p", { class: "small muted", id: "areas-note", style: "margin:1rem 0 0", text: "These readings reflect traditional Jyotisha interpretations. They describe possible themes and periods of emphasis, not certain outcomes. Astrology is not scientifically established as a predictive method." }),
      el("div", { style: "margin-top:1.25rem" }, yogaCard())
    ];
  }

  /* ---------- export ---------- */

  var REPORTS = [
    { kind: "kundali", title: "Traditional Janma Kundali", sub: "One-page chart", file: "Janma-Kundali.pdf", pages: "1 page, landscape",
      desc: "Your one-page birth chart reference.",
      holds: ["D1 Rāśi chart with degrees", "Birth details and birth identity", "Planetary positions with Nakshatra and Pada", "Mahadasha and Antardasha tables"] },
    { kind: "essential", title: "Essential Janma Patrika", sub: "Quick reference", file: "Janma-Patrika-Essential.pdf", pages: "About 4 pages",
      desc: "Key chart details, planetary placements and current Dasha.",
      holds: ["Rashi, Nakshatra, Pada and Lagna, explained simply", "D1 and D9 charts and planetary positions", "Your current planetary periods, read from your chart", "Upcoming periods and the complete Mahadasha reference"] },
    { kind: "comprehensive", title: "Comprehensive Janma Patrika", sub: "Full report", file: "Janma-Patrika-Comprehensive.pdf", pages: "About 28 pages",
      desc: "Detailed chart analysis and interpretations across 16 areas of life.",
      holds: ["All 13 divisional charts", "All 16 life areas with practical examples", "Yoga analysis, condition by condition", "Dasha periods, method, limits and a glossary"] }
  ];
  function paperSize() {
    if (state.paper) return state.paper;
    var lang = (navigator.language || "").toLowerCase();
    return /^(en-us|en-ca|es-us|es-mx|fr-ca)/.test(lang) ? "letter" : "a4";
  }
  /* Ask the server for a file. Resolves only when the whole file has arrived, so nothing is reported as done before it is. */
  function fetchFile(path) {
    return fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(state.lastBody) })
      .then(function (res) {
        if (!res.ok) {
          return res.json().catch(function () { return {}; }).then(function (j) {
            throw new Error((j.detail && j.detail.message) || ("The file could not be prepared (" + res.status + "). Please try again."));
          });
        }
        var pages = res.headers.get("X-Report-Pages"), fp = res.headers.get("X-Report-Fingerprint");
        return res.blob().then(function (blob) {
          if (!blob.size) throw new Error("The file arrived empty. Please try again.");
          return { blob: blob, pages: pages ? +pages : null, fingerprint: fp };
        });
      });
  }
  function saveBlob(blob, file, view) {
    var url = URL.createObjectURL(blob);
    var a = view ? el("a", { href: url, target: "_blank", rel: "noopener" }) : el("a", { href: url, download: file });
    document.body.appendChild(a); a.click(); a.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, view ? 60000 : 4000);
  }
  // Used by every download button. eventKey names the usage event, sent only after the file has been handed to the browser.
  function downloadPdf(btn, query, file, busy, eventKey, done) {
    if (!state.lastBody || btn.disabled) return;
    var label = btn.getAttribute("data-label") || btn.textContent;
    btn.setAttribute("data-label", label);
    btn.disabled = true; btn.textContent = busy || "Preparing your report";
    fetchFile("/v1/report.pdf" + (query || "")).then(function (r) {
      saveBlob(r.blob, file, false);
      trackEvent(eventKey || "kundali");
      btn.textContent = "Saved to your Downloads folder";
      if (done) done(r);
      window.setTimeout(function () { btn.disabled = false; btn.textContent = label; }, 3000);
    }).catch(function (err) {
      btn.disabled = false; btn.textContent = "Try again";
      if (done) done(null, err); else btn.title = err.message;
    });
  }
  /* The one way to reach reports from any other tab. It only opens the Downloads tab. Nothing is built or saved by it. */
  function viewDownloads(cls, focus) {
    return el("button", { class: cls || "btn quiet", type: "button", "data-action": "open-downloads", text: "View downloads",
      onclick: function () { state.dlFocus = focus || null; go("app", "downloads"); } });
  }
  function paperChoice() {
    var sel = el("select", { id: "paper-size", "aria-label": "Paper size for the one page Kundali", onchange: function (e) { state.paper = e.target.value; } },
      el("option", { value: "letter", text: "US Letter" }), el("option", { value: "a4", text: "A4" }));
    sel.value = paperSize();
    return el("label", { class: "paper-choice small" }, el("span", { text: "Paper size for the one page Kundali" }), sel);
  }
  function clockNow() {
    var d = new Date(), h = d.getHours(), m = d.getMinutes();
    return (h % 12 === 0 ? 12 : h % 12) + "." + (m < 10 ? "0" : "") + m + (h < 12 ? " am" : " pm");
  }
  function tabDownloads(rec) {
    state.downloads = state.downloads || {};
    var b = rec.birth_identity;
    function card(r) {
      var status = el("p", { class: "small dl-status", role: "status", "data-status": r.kind });
      var problem = el("div", { class: "notice error", role: "alert", hidden: true });
      function show() {
        var d = state.downloads[r.kind];
        status.textContent = d ? "Downloaded today at " + d.at + ". " + d.pages + (d.pages === 1 ? " page." : " pages.") : "";
        status.hidden = !d;
      }
      function done(res, err) {
        if (err) { problem.hidden = false; problem.textContent = err.message + " Nothing was saved. Press Try again."; return; }
        problem.hidden = true;
        state.downloads[r.kind] = { at: clockNow(), pages: res.pages || 1, fingerprint: res.fingerprint || rec.fingerprint.slice(0, 16) };
        show();
      }
      var q = "?kind=" + r.kind + "&paper=" + paperSize();
      var view = el("button", { class: "btn quiet", type: "button", "data-action": "view-" + r.kind, text: "View",
        onclick: function (e) {
          var btn = e.currentTarget; btn.disabled = true; btn.textContent = "Opening";
          fetchFile("/v1/report.pdf?kind=" + r.kind + "&paper=" + paperSize()).then(function (res) { saveBlob(res.blob, r.file, true); done(res); })
            .catch(function (err) { done(null, err); }).then(function () { btn.disabled = false; btn.textContent = "View"; });
        } });
      show();
      return el("div", { class: "card dl-card" + (state.dlFocus === r.kind ? " dl-focus" : ""), "data-report": r.kind },
        el("h3", { text: r.title }),
        el("p", { text: r.desc }),
        el("p", { class: "small muted", text: "PDF · " + r.pages }),
        status, problem,
        el("div", { class: "actions" },
          el("button", { class: "btn", type: "button", "data-action": "download-" + r.kind, text: "Download PDF",
            onclick: function (e) { downloadPdf(e.currentTarget, "?kind=" + r.kind + "&paper=" + paperSize(), r.file, "Preparing " + r.title, r.kind, done); } }),
          view));
    }
    var zipStatus = el("p", { class: "small", role: "status", id: "zip-status", hidden: true });
    // One divisional chart by itself. A different file from the three reports, so it has its own small row here and nowhere else.
    var pick = el("select", { id: "single-chart", "aria-label": "Divisional chart" }, Object.keys(state.bundle.vargas).map(Number).sort(function (x, y) { return x - y; }).map(function (n) {
      return el("option", { value: String(n), text: "D" + n + " · " + (n === 1 ? "Rāśi" : state.bundle.vargas[String(n)].name) });
    }));
    pick.value = String(state.varga || 1);
    var focus = state.dlFocus; state.dlFocus = null;                       // used once, for this opening of the tab
    if (focus) window.setTimeout(function () {
      var target = focus === "single" ? document.getElementById("more-downloads") : document.querySelector('[data-report="' + focus + '"]');
      if (target && target.scrollIntoView) target.scrollIntoView({ block: "center" });
    }, 0);
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Your PDF reports" }),
        el("span", { class: "muted small", text: "Three reports. Choose the level of detail you need." })),
      el("p", { class: "small muted", id: "downloads-for", style: "margin:0 0 1rem", text: "For the chart of " + niceDate(rec.input.birth_date) + ", " + niceTime(rec.input.birth_time) + ", " + (rec.input.place_name || "the place entered") +
        ". Each report is built from your current chart when you press Download PDF." }),
      el("div", { class: "dl-grid" }, REPORTS.map(card)),
      el("div", { class: "card" + (focus === "single" ? " dl-focus" : ""), id: "more-downloads", style: "margin-top:1.25rem" },
        el("h3", { text: "Other files" }),
        el("div", { class: "more-row" },
          el("label", { class: "small", for: "single-chart", text: "One divisional chart, one page" }), pick,
          el("button", { class: "btn quiet", type: "button", "data-action": "download-chart", text: "Download PDF",
            onclick: function (e) { var n = pick.value; downloadPdf(e.currentTarget, "?varga=" + n, "Janma-Patrika-D" + n + ".pdf", null, "single"); } })),
        el("div", { class: "more-row" },
          el("span", { class: "small", text: "All three reports in one ZIP file" }),
          el("button", { class: "btn quiet", type: "button", "data-action": "download-zip", text: "Download all three (ZIP)",
            onclick: function (e) {
              var btn = e.currentTarget; btn.disabled = true; btn.textContent = "Preparing all three reports"; zipStatus.hidden = false; zipStatus.textContent = "";
              fetchFile("/v1/reports.zip?paper=" + paperSize()).then(function (res) {
                saveBlob(res.blob, "Janma-Patrika-Reports.zip", false); trackEvent("zip");
                zipStatus.textContent = "Saved to your Downloads folder at " + clockNow() + ".";
                btn.disabled = false; btn.textContent = "Download all three (ZIP)";
              }).catch(function (err) {
                zipStatus.textContent = err.message + " Nothing was saved. The three PDF buttons above still work.";
                btn.disabled = false; btn.textContent = "Try again";
              });
            } })),
        zipStatus,
        paperChoice())
    ];
  }

  /* ---------- consultation ---------- */

  function askAbout(question, contextTopic) { go("app", "ask"); sendQuestion(question, contextTopic); }

  function sendQuestion(text, contextTopic) {
    text = (text || "").trim();
    if (!text || state.chatBusy || !state.lastBody) return;
    var last = contextTopic || null;
    if (!last) for (var i = state.chat.length - 1; i >= 0; i--) { if (state.chat[i].role === "bot" && state.chat[i].answer) { last = state.chat[i].answer.topic; break; } }
    state.chat.push({ role: "user", text: text });
    state.chatBusy = true;
    render();
    post("/v1/ask", { question: text.slice(0, 400), depth: "detailed", context_topic: last }).then(function (a) {
      state.chat.push({ role: "bot", answer: a });
      trackEvent("question");
    }).catch(function (err) {
      state.chat.push({ role: "bot", error: err.message + " No answer was produced." });
    }).then(function () {
      state.chatBusy = false; render();
      var log = document.getElementById("chat-log");
      if (log && log.lastElementChild) log.lastElementChild.scrollIntoView({ behavior: "smooth", block: "start" });
      var box = document.getElementById("chat-input"); if (box) box.focus({ preventScroll: true });
    });
  }

  /* One answer, up to three views of it. The main answer, a simple explanation and the technical details.
     A view replaces what is shown inside the same card. It is never added to the conversation as a new question.
     Each view is fetched once for this answer and kept under its own mode name, so the two can never be mixed up. */
  var MODE_LABELS = [["simple", "Simple explanation"], [null, "Explore my chart"], ["technical", "Technical interpretation"]];
  function setMode(m, mode) {
    if (m.modeBusy) return;
    m.modeError = null;
    m.views = m.views || {};
    if (!mode || m.views[mode]) { m.mode = mode; render(); return; }
    m.modeBusy = mode; render();
    post("/v1/ask", { question: mode === "simple" ? "Simple explanation" : "Technical interpretation", depth: "detailed", context_topic: m.answer.topic, mode: mode }).then(function (a) {
      if (a.mode !== mode) throw new Error("The answer came back in the wrong mode.");
      m.views[mode] = a; m.mode = mode;
    }).catch(function (err) {
      m.modeError = "That view could not be opened just now. " + err.message + " The main answer is still shown.";
    }).then(function () { m.modeBusy = null; render(); });
  }
  function answerNode(m) {
    var shown = m.mode && m.views && m.views[m.mode] ? m.views[m.mode] : m.answer;
    var node = readingNode(shown);
    node.setAttribute("data-mode", m.mode || "main");
    if (m.answer.modes && m.answer.modes.length) {
      var strip = el("div", { class: "mode-strip no-print", role: "group", "aria-label": "How this answer is explained" }, MODE_LABELS.map(function (pair) {
        var on = (m.mode || null) === pair[0], busy = m.modeBusy === pair[0] && pair[0];
        return el("button", { class: "mode-btn" + (on ? " on" : ""), type: "button", "aria-pressed": on ? "true" : "false", disabled: !!m.modeBusy,
          "data-action": pair[0] ? "ask-" + pair[0] : "ask-main", text: busy ? "Preparing" : pair[1], onclick: function () { setMode(m, pair[0]); } });
      }));
      node.insertBefore(strip, node.children[1] || null);
      if (m.modeError) node.insertBefore(el("div", { class: "notice error", role: "alert", text: m.modeError }), strip.nextSibling);
    }
    return node;
  }

  function tabAsk() {
    var starters = ["Explain my birth chart in simple English", "What does my Nakshatra mean?", "What does my current Dasha mean in everyday terms?", "Which yogas are actually present?",
      "How does my chart relate to my career?", "When is my marriage window and what kind of partner?",
      "Why is Saturn important in my chart?", "How does my Navamsa compare with my birth chart?", "Tell me about my 10th house", "Which yogas are in my chart?", "Give me my full reading"];
    var lastAnswer = null;
    state.chat.forEach(function (m) { if (m.role === "bot" && m.answer) lastAnswer = m.answer; });
    var chips = (lastAnswer && lastAnswer.suggested_followups && lastAnswer.suggested_followups.length ? lastAnswer.suggested_followups : starters);
    var input = el("input", { type: "text", id: "chat-input", maxlength: "400", autocomplete: "off", placeholder: "For example, what is the link between my 10th house and my career", "aria-label": "Your question" });
    var form = el("form", { class: "chat-form", onsubmit: function (e) { e.preventDefault(); sendQuestion(input.value); } },
      input, el("button", { class: "btn", type: "submit", disabled: state.chatBusy }, state.chatBusy ? "Reading the chart" : "Ask"));
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Ask Jyotisha" }),
        el("span", { class: "muted small", text: "Every answer is drawn from the placements in your chart." })),
      el("div", { class: "card" },
        el("div", { id: "chat-log", class: "chat-log", "aria-live": "polite" },
          state.chat.length ? state.chat.map(function (m) {
            if (m.role === "user") return el("div", { class: "msg user", text: m.text });
            if (m.error) return el("div", { class: "msg bot" }, el("div", { class: "notice error", text: m.error }));
            return answerNode(m);
          }) : el("p", { class: "muted", text: "Ask about any part of your chart, or begin with one of the questions below. Follow up questions refer to the last answer." })),
        el("div", { class: "chips", style: "margin:1rem 0" }, chips.map(function (c) {
          return el("button", { class: "chip", type: "button", text: c, onclick: function () { sendQuestion(c); } });
        })),
        form),
      el("p", { class: "small muted", style: "margin-top:1rem", text: "Answers apply traditional Parashari principles to your calculated chart. Questions about death, length of life, remedies and gemstones are not answered. Your questions are not stored." })
    ];
  }

  function tabLearn() {
    var holder = el("div");
    function draw() {
      holder.textContent = "";
      if (!state.lessons) { holder.appendChild(el("p", { class: "muted", text: "Preparing lessons from your chart" })); return; }
      state.lessons.forEach(function (l, i) {
        holder.appendChild(el("details", { class: "card lesson", open: i === 0 },
          el("summary", null, el("h3", { text: l.title, style: "display:inline" })),
          el("p", { style: "margin-top:.8rem", text: l.principle }),
          h4("In your chart"), list(l.in_your_chart),
          h4("Exceptions"), el("p", { class: "small", text: l.exception }),
          h4("A contrasting case"), el("p", { class: "small", text: l.contrast })));
      });
    }
    if (!state.lessons && state.lastBody) {
      post("/v1/learn").then(function (r) { state.lessons = r.lessons; draw(); })
        .catch(function (err) { holder.textContent = ""; holder.appendChild(el("div", { class: "notice error", text: err.message })); });
    }
    draw();
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Learn Jyotisha" }),
        el("span", { class: "muted small", text: "Each principle is shown through your own chart." })),
      glossaryCard(),
      el("div", { class: "section-title", style: "margin-top:1.5rem" }, el("h2", { text: "Lessons from your chart" })),
      el("div", { class: "profile" }, holder),
      el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Ask Jyotisha", onclick: function () { go("app", "ask"); } }))
    ];
  }

  /* ---------- settings ---------- */

  /* Sample chart. The invented birth shown on the landing page, opened in the full application. It is calculated by the
     same engine through the same request as a visitor's chart. Nothing is saved and nothing is counted. */
  function openSample() {
    if (!state.sample) return;
    var inp = state.sample.record.input;
    var body = { birth_date: inp.birth_date, birth_time: inp.birth_time, latitude: inp.latitude, longitude: inp.longitude,
      place_name: inp.place_name, timezone_id: inp.timezone_id || null, config: { ayanamsha: "lahiri", node_type: "mean" } };
    state.view = "loading"; render();
    state.lastBody = body;
    api("/v1/chart", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(function (bundle) {
      state.bundle = bundle; state.record = bundle.record;
      state.lessons = null; state.areas = null; state.areasError = null; state.areaCache = {}; state.periods = {}; state.dsel = null; state.downloads = {};
      state.chat = []; state.varga = 1; state.selected = "Moon"; state.areaKey = null;
      state.sampleMode = true; state.confirmed = true;
      go("app", "dashboard");
    }).catch(function (err) {
      state.record = null; state.view = "landing"; state.startError = "The sample chart could not be opened just now. " + err.message; render();
    });
  }
  function exitSample(toForm) {
    var keep = state.form;
    state.sampleMode = false;
    resetChart();
    state.form = keep;
    if (toForm) { go("form"); return; }
    state.view = "landing"; render();
    openSaved();                                     // a visitor who had a chart of their own gets it back
  }
  function sampleBanner() {
    return el("div", { class: "sample-banner", id: "sample-banner", role: "note" },
      el("p", null, el("strong", { text: "Sample chart. " }),
        "Illustrative birth details, calculated using the same engine as your chart. Nothing here describes you."),
      el("div", { class: "actions" },
        el("button", { class: "btn", type: "button", "data-action": "sample-create", text: "Create my birth chart", onclick: function () { exitSample(true); } }),
        el("button", { class: "btn quiet", type: "button", "data-action": "sample-close", text: "Close the sample", onclick: function () { exitSample(false); } })));
  }

  /* What deleting removes, said the same way wherever it is offered. Checked against the code. The only thing this application saves anywhere
     is one entry in this browser's storage, holding the birth details and the calculation settings. The server keeps nothing. */
  var DELETE_REMOVES = ["Your date, time and place of birth saved in this browser", "Your calculation settings", "The chart, readings and questions now open on this page"];
  var DELETE_KEEPS = ["PDF reports you have already downloaded. They stay on your device until you delete them yourself",
    "Details saved in a different browser or on a different device. Delete them there in the same way"];
  function deleteDetails() {
    var wasSample = state.sampleMode;
    state.sampleMode = false;                        // deleting always means the visitor's own saved details
    clearSaved();
    resetChart();
    state.config = { ayanamsha: "lahiri", node_type: "mean" };
    state.downloads = {}; state.startError = null; state.deleted = true;
    if (wasSample) state.sample = state.sample || null;
    go("landing");
  }
  /* A two step control. The first press explains, the second deletes. No browser dialog is used. */
  function deleteControl(id, label) {
    var box = el("div", { class: "delete-control", id: id });
    function idle() {
      box.textContent = "";
      box.appendChild(el("button", { class: "btn danger", type: "button", "data-action": "delete-ask", text: label, onclick: ask }));
    }
    function ask() {
      box.textContent = "";
      box.appendChild(el("div", { class: "notice warn delete-confirm", role: "alertdialog", "aria-label": "Delete my birth details" },
        el("p", null, el("strong", { text: "Delete your birth details from this browser?" })),
        el("p", { class: "small", text: "This removes" }), list(DELETE_REMOVES),
        el("p", { class: "small", text: "This does not remove" }), list(DELETE_KEEPS),
        el("p", { class: "small", text: "Nothing needs deleting on our server, because your details are never stored there. This cannot be undone. You can enter your details again at any time." }),
        el("div", { class: "actions" },
          el("button", { class: "btn danger", type: "button", "data-action": "delete-yes", text: "Yes, delete my birth details", onclick: deleteDetails }),
          el("button", { class: "btn quiet", type: "button", "data-action": "delete-no", text: "Keep them", onclick: idle }))));
      var yes = box.querySelector('[data-action="delete-no"]'); if (yes) yes.focus();
    }
    idle();
    return box;
  }

  function resetChart() {
    state.record = null; state.bundle = null; state.chat = []; state.lessons = null; state.lastBody = null; state.varga = 1;
    state.confirmed = false; state.selected = "Moon"; state.areas = null; state.areaCache = {}; state.areaKey = null; state.periods = {}; state.dsel = null;
    state.form = { birth_date: "", birth_time: "", place: null, fold: null, uncertain: false };
  }

  function tabSettings(rec) {
    var status = el("p", { class: "small", role: "status" });
    function select(id, value, options, onchange) {
      return el("select", { id: id, onchange: onchange }, options.map(function (o) {
        return el("option", { value: o[0], selected: o[0] === value, text: o[1] });
      }));
    }
    function recalc() {
      status.textContent = "Recalculating";
      calculate().then(function () { save(); render(); }).catch(function (err) {
        status.textContent = err.message + " The previous chart is still shown.";
      });
    }
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Settings" })),
      el("div", { class: "grid two" },
        el("div", { class: "card" },
          el("h3", { text: "Calculation settings" }),
          el("div", { class: "field" }, el("label", { for: "set-ayan", text: "Ayanamsha" }),
            select("set-ayan", state.config.ayanamsha, [["lahiri", AYANAMSHA_LABEL.lahiri], ["krishnamurti", AYANAMSHA_LABEL.krishnamurti], ["raman", AYANAMSHA_LABEL.raman]],
              function (e) { state.config.ayanamsha = e.target.value; recalc(); }),
            el("p", { class: "hint", text: "Lahiri is the default. Another ayanamsha shifts every position by the same small amount and can change a sign or Nakshatra near a boundary. The interpretation framework stays Parashari." })),
          el("div", { class: "field" }, el("label", { for: "set-node", text: "Rahu and Ketu" }),
            select("set-node", state.config.node_type, [["mean", "Mean node (default)"], ["true", "True node"]],
              function (e) { state.config.node_type = e.target.value; recalc(); })),
          status,
          h4("Settings in use"), el("div", { id: "conventions" }, conventions(rec)),
          el("p", { class: "small muted", style: "margin-top:.75rem;overflow-wrap:anywhere", text: "Calculation fingerprint " + rec.fingerprint.slice(0, 16) + ". Two charts with the same fingerprint used identical inputs and settings." }),
          el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Methodology", onclick: function () { go("method"); } }))
        ),
        el("div", { class: "stack" },
          el("div", { class: "card" },
            el("h3", { text: "Your birth details" }), birthSummary(rec),
            el("div", { class: "actions" },
              el("button", { class: "btn quiet", type: "button", text: "Edit birth details", onclick: function () { go("form"); } }))
          ),
          el("div", { class: "card", id: "privacy-card" },
            el("h3", { text: "Your privacy and your data" }),
            el("p", { class: "small", text: "Your birth details are kept only in this browser on this device, so the chart opens again next time. They are sent to the calculation engine to compute the chart and its readings, and are not stored there. Questions and answers are not saved." }),
            el("p", { class: "small", text: "You can delete everything this application has saved at any time." }),
            deleteControl("delete-settings", "Delete my birth details"),
            el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Privacy and terms", onclick: function () { go("privacy"); } })))
        )
      ),
      el("div", { style: "margin-top:1.25rem" }, sensitivityCard())
    ];
  }

  /* ---------- methodology and privacy ---------- */

  function backButton() {
    return el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Back", onclick: function () { state.record && state.confirmed ? go("app") : go("landing"); } }));
  }
  function sec(h, ps) { return el("div", { class: "card" }, el("h3", { text: h }), ps.map(function (t) { return typeof t === "string" ? el("p", { class: "small", text: t }) : t; })); }

  /* Sources and methodology. Short, and honest about what is used and what is only planned. Filled from the engine's own register. */
  function sourcesSection() {
    var box = el("div", { id: "sources-method" }, el("p", { class: "muted small", text: "Loading the source register" }));
    api("/v1/sources", undefined, true).then(function (s) {
      function group(title, rows) { return el("div", { class: "source-group" }, el("h4", { text: title }), el("ul", { class: "convention-list" }, rows)); }
      box.textContent = "";
      box.appendChild(group("Calculation standards", s.calculation.map(function (c) { return convRow(c.name, c.role + ". " + c.how + "."); })
        .concat([convRow("Versions in use", "Swiss Ephemeris " + s.runtime.swiss_ephemeris_library + ", time zone data " + s.runtime.tzdata)])));
      box.appendChild(group("Validation", s.validation.map(function (c) { return convRow(c.name, (c.status === "used" ? "" : "Not yet done. ") + c.role + ". " + c.how + "."); })));
      box.appendChild(group("Classical texts", s.classical.map(function (c) { return convRow(c.work, c.status_words + "."); })));
      box.appendChild(el("p", { class: "small", id: "sources-claim", text: "My Janma Patrika does not yet claim to be based on these texts. " + s.rules_verified + " of its " + s.rules_total +
        " interpretive rules have been verified against a named edition, chapter and verse. Until a rule is verified, readings describe it as a commonly taught Parashari principle and cite no source." }));
      box.appendChild(group("Interpretation approach", [convRow("Method", s.language_model), convRow("School", s.school + "."),
        convRow("Traceability", "Each life area reading lists the principles it applied under Traditional principles behind this reading.")]));
      box.appendChild(group("Historical context", s.context.map(function (c) { return convRow(c.author, c.title + ". " + c.detail + "."); })));
      box.appendChild(el("p", { class: "small muted", text: "Astronomical references check positions and times. Classical texts would support interpretations. Historical scholarship gives background. None of these shows that astrological prediction is valid." }));
    }).catch(function () { box.textContent = ""; box.appendChild(el("p", { class: "small muted", text: "The source register could not be loaded just now." })); });
    return sec("Sources and methodology", [box]);
  }

  function viewMethod() {
    return el("div", { class: "narrow stack" },
      el("div", null, el("div", { class: "eyebrow", text: "Methodology" }), el("h2", { text: "How My Janma Patrika works" }),
        el("p", { class: "muted", text: "The method is stated in full so that anyone who knows Jyotisha can reproduce a chart and compare it." })),
      sec("Astronomy", [el("ul", { class: "convention-list" },
        convRow("Ephemeris", "Swiss Ephemeris, JPL based data files"),
        convRow("Zodiac", "Sidereal"),
        convRow("Ayanamsha", "Lahiri (Chitrapaksha), with Krishnamurti and Raman as options"),
        convRow("Positions", "Apparent geocentric"),
        convRow("Rahu and Ketu", "Mean node, with true node as an option"),
        convRow("Time", "Local clock time, converted by the time zone rules in force on the birth date"),
        convRow("Supported years", "1201 to 2399")),
        "Rashi, Nakshatra, Pada and divisional chart boundaries are computed with exact fractions, so a planet on a boundary is never misplaced by rounding. A chart close to a boundary carries a notice."]),
      sec("Jyotisha framework", [el("ul", { class: "convention-list" },
        convRow("Framework", "Parashari"),
        convRow("Houses", "Whole sign from the Lagna"),
        convRow("Lunar mansions", "27 Nakshatras, 4 Padas each"),
        convRow("Timing", "Vimshottari Dasha, year of 365.25 days"),
        convRow("Aspects", "Whole sign. 7th for all, Mars 4 and 8, Jupiter 5 and 9, Saturn 3 and 10"),
        convRow("Divisional charts", "D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D30, D60")),
        "Jaimini, Krishnamurti Paddhati and Western techniques are not mixed into the readings."]),
      sec("The chart layout", ["The Rāśi chart is drawn in the fixed sign layout, known as the South Indian format, where each sign keeps its box and the planets move. Other regions draw the same chart with the houses fixed, or as a circle. These are drawing conventions. The positions and the calculations are identical in every layout, and none is more accurate than another."]),
      sec("How the calculations are checked", ["Planetary positions are compared with an independent astronomical library and with published equinox and lunation times. Charts, divisional charts and Dasha dates are compared with an established Jyotisha library across many random births. One fixed chart is validated number by number, and every boundary of sign, Nakshatra and Pada is tested just before, exactly at and just after.",
        "These checks cover astronomy and arithmetic. They say nothing about whether an interpretation is true."]),
      sec("How the readings are produced", ["Every reading is produced by fixed rules applied to the calculated chart. The same chart always gives the same reading. No language model writes or alters any of it.",
        "Each area of life is judged from its houses, their lords, the planets placed in and aspecting those houses, the natural significators, the related divisional chart and the Dasha periods of the planets involved. A yoga is named only when every condition in its definition is met, and the placements that meet it are shown.",
        "The rules are the commonly taught Parashari principles. They have not yet been checked verse by verse against the classical texts by a reviewer, and the readings have not been reviewed by a practicing astrologer. For that reason no verse is quoted and no classical authority is claimed.",
        "The main factors of each area are weighed by how they interact. They are not counted, and cancellation rules such as Neecha Bhanga are not applied."]),
      sourcesSection(),
      sec("What a reading is", ["Jyotisha is a traditional interpretive practice and is not scientifically established prediction. A reading describes tendencies and periods of emphasis. It never guarantees an event, and it is not medical, financial or legal advice.",
        "Questions about death, length of life, remedies, gemstones, lucky numbers and chart matching are declined."]),
      backButton());
  }

  function viewPrivacy() {
    return el("div", { class: "narrow stack" },
      el("div", null, el("div", { class: "eyebrow", text: "Privacy and terms" }), el("h2", { text: "Your details and how they are handled" })),
      sec("What you enter", ["A date, a time and a place of birth. Nothing else is asked for. There are no accounts, and no name, email or phone number is collected."]),
      sec("Where it is kept", ["Your birth details are saved only in your own browser on your own device, so the chart opens again next time. You can remove them at any time under Settings, Delete my birth details.",
        "To calculate a chart or a reading, your browser sends those details to this site's server. The server calculates the result, returns it and keeps nothing. It has no database of people or charts, writes no birth detail to its logs, and creates the PDF in memory without saving a file.",
        "Questions you ask and the answers are not saved. They disappear when you close the page."]),
      sec("What is not done", [COUNTING
        ? "No advertising and no cookies. This site counts visits with GoatCounter, a privacy focused counter. It records which screen was opened, the site you came from, and your browser type, screen size and country. It never receives your birth details, your chart or your questions."
        : "No advertising, no tracking, no analytics and no cookies.", "No outside company receives your birth details, your chart or your questions.", "The hosting provider may keep ordinary technical logs such as the time and address of requests, as all web hosts do."]),
      sec("Terms", ["My Janma Patrika is provided for study and reflection. Nothing here is a prediction, a guarantee, or medical, financial, legal or other professional advice. Do not make important decisions on the basis of a reading.",
        "The software is open source under the GNU Affero General Public License version 3 and comes with no warranty."]),
      backButton());
  }

  /* ---------- app shell ---------- */

  function viewApp() {
    var rec = state.record;
    if (!rec) return viewLanding();
    if (state.tab === "kundli") return tabKundli(rec);
    if (state.tab === "planets") return tabPlanets(rec);
    if (state.tab === "dasha") return tabDasha(rec);
    if (state.tab === "areas") return tabAreas();
    if (state.tab === "ask") return tabAsk();
    if (state.tab === "learn") return tabLearn();
    if (state.tab === "downloads") return tabDownloads(rec);
    if (state.tab === "settings") return tabSettings(rec);
    return tabDashboard(rec);
  }

  function render() {
    renderNav();
    app.textContent = "";
    var view = state.view === "privacy" ? viewPrivacy()
      : state.view === "method" ? viewMethod()
      : state.view === "loading" ? el("div", { class: "narrow loading-card card", role: "status" },
          el("span", { class: "spinner dark", "aria-hidden": "true" }),
          el("div", null, el("h2", { text: "Opening your chart" }),
            el("p", { class: "muted", text: "Your chart is calculated afresh each time from your saved birth details." })))
      : state.view === "form" ? viewForm()
      : state.view === "confirm" ? viewConfirm()
      : state.view === "app" ? viewApp()
      : viewLanding();
    if (state.view === "app" && state.sampleMode) app.appendChild(sampleBanner());
    append(app, view);
  }

  /* ---------- start ---------- */

  document.getElementById("privacy-link").addEventListener("click", function () { go("privacy"); });
  document.getElementById("method-link").addEventListener("click", function () { go("method"); });
  document.getElementById("brand").addEventListener("click", function () {
    if (state.sampleMode) { exitSample(false); return; }
    state.record && state.confirmed ? go("app", "dashboard") : go("landing");
  });

  function openSaved() {
    var saved = loadSaved();
    if (saved && saved.form && saved.form.place && saved.form.birth_date && (saved.form.birth_time || saved.form.uncertain)) {
      state.form = saved.form;
      if (saved.config) state.config = saved.config;
      var linked = tabFromAddress();
      state.view = "loading";
      // Results are never read from storage. The chart is recalculated by the engine every time.
      calculate().then(function () {
        state.confirmed = !!saved.confirmed;
        state.view = state.confirmed ? "app" : "confirm";
        if (state.confirmed && linked) state.tab = linked;                 // a link such as #downloads opens that tab
        render();
      }).catch(function (err) {
        state.record = null; state.view = "landing";
        state.startError = "Your saved chart could not be opened just now. " + err.message;
        render();
      });
    }
    render();
  }

  // The landing page chart. Real engine output for an invented birth.
  api("/v1/sample").then(function (s) { state.sample = s; if (state.view === "landing") render(); })
    .catch(function () { /* the landing page works without the chart */ });

  // The 12 sign names for empty chart boxes come from the engine, not from this file.
  api("/v1/conventions").then(function (c) {
    if (c && c.rashis) { state.signNames = {}; c.rashis.forEach(function (r) { state.signNames[r.number] = r.name; }); if (state.view !== "form") render(); }
  }).catch(function () { /* boxes without planets stay unlabelled until the engine answers */ });

  /* Details deleted in one tab are gone from every other open tab of this site too, not only from storage. */
  window.addEventListener("storage", function (e) {
    if (e.key === STORE_KEY && e.newValue === null && !state.sampleMode && (state.record || state.form.birth_date || state.form.place)) {
      resetChart(); state.config = { ayanamsha: "lahiri", node_type: "mean" }; state.downloads = {}; state.deleted = true;
      state.view = "landing"; render();
    }
  });
  window.addEventListener("popstate", function () {
    var t = tabFromAddress();
    if (state.record && state.confirmed && (state.view === "app" || t)) {
      state.view = "app"; state.tab = t || "dashboard"; render(); window.scrollTo(0, 0);
    }
  });
  openSaved();
  wakeEngine(false);          // start waking the engine while the landing page is read. Never blocks the page
})();
