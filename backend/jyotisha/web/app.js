/* My Janma Patrika web interface.
 *
 * Rule. This file computes nothing astrological. Every sign, Nakshatra, Pada,
 * house and degree shown on screen is read from the backend calculation record.
 * The only fixed table here is the layout of the South Indian chart, which is
 * a drawing convention (which sign sits in which box), not a calculation.
 */
(function () {
  "use strict";

  var STORE_KEY = "jyotisha.profile.v1";
  var FEEDBACK_URL = "https://github.com/supriyarajeev/my-janma-patrika/issues/new";

  // South Indian fixed sign layout. rashi_number -> [row, column] on a 4 by 4 grid.
  // Meena top left, then clockwise.
  var SIGN_CELLS = {
    12: [1, 1], 1: [1, 2], 2: [1, 3], 3: [1, 4],
    4: [2, 4], 5: [3, 4],
    6: [4, 4], 7: [4, 3], 8: [4, 2], 9: [4, 1],
    10: [3, 1], 11: [2, 1]
  };
  var ABBR = { Lagna: "Asc", Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju", Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke" };
  var AYANAMSHA_LABEL = { lahiri: "Lahiri (Chitrapaksha)", krishnamurti: "Krishnamurti (KP)", raman: "B. V. Raman" };

  var state = {
    view: "landing",
    tab: "dashboard",
    form: { birth_date: "", birth_time: "", place: null, fold: null },
    config: { ayanamsha: "lahiri", node_type: "mean" },
    record: null,
    bundle: null,
    varga: 1,
    chat: [],
    chatDepth: "simple",
    chatBusy: false,
    lessons: null,
    signNames: null,
    confirmed: false,
    selected: "Moon",
    sample: null,
    startError: null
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
  function begin() {
    pending++;
    if (!slowTimer) slowTimer = window.setTimeout(function () {
      if (pending > 0 && slowNote) {
        slowNote.textContent = "Waking up the calculation engine. After a quiet spell the first request can take up to a minute. Please keep this page open.";
        slowNote.hidden = false;
      }
    }, 4000);
  }
  function finish() {
    pending = Math.max(0, pending - 1);
    if (pending === 0) { window.clearTimeout(slowTimer); slowTimer = null; if (slowNote) slowNote.hidden = true; }
  }
  var RETRY_WAIT = [2500, 6000, 12000];
  function wait(ms) { return new Promise(function (resolve) { window.setTimeout(resolve, ms); }); }
  function attempt(path, options, n) {
    return fetch(path, options).then(function (res) {
      return res.json().catch(function () { return null; }).then(function (body) {
        if (!res.ok) {
          var detail = body && body.detail;
          if (!detail && (res.status === 502 || res.status === 503 || res.status === 504) && n < RETRY_WAIT.length) {
            return wait(RETRY_WAIT[n]).then(function () { return attempt(path, options, n + 1); });
          }
          var err = new Error(
            (detail && detail.message) ||
            (Array.isArray(detail) && detail[0] && detail[0].msg) ||
            (res.status === 429 ? "Too many requests in a short time. Please wait a minute and try again."
              : "The calculation service returned an error (" + res.status + "). Please try again.")
          );
          err.status = res.status;
          err.detail = detail;
          throw err;
        }
        return body;
      });
    }, function () {
      if (n < RETRY_WAIT.length) return wait(RETRY_WAIT[n]).then(function () { return attempt(path, options, n + 1); });
      throw new Error("Could not reach the calculation service. Please check your internet connection and try again.");
    });
  }
  function api(path, options) {
    begin();
    return attempt(path, options, 0).then(function (v) { finish(); return v; }, function (e) { finish(); throw e; });
  }

  function loadSaved() {
    try {
      var raw = window.localStorage.getItem(STORE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) { return null; }
  }
  function save() {
    try {
      window.localStorage.setItem(STORE_KEY, JSON.stringify({
        form: state.form, config: state.config, confirmed: state.confirmed
      }));
    } catch (e) { /* storage unavailable, the session still works */ }
  }
  function clearSaved() {
    try { window.localStorage.removeItem(STORE_KEY); } catch (e) { /* nothing to clear */ }
  }

  function placeLabel(p) {
    if (!p) return "";
    var parts = [p.name];
    if (p.admin1 && /^[A-Za-z]{2,3}$/.test(p.admin1)) parts.push(p.admin1);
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
      if (!COUNTING || !window.goatcounter || !window.goatcounter.count) return;
      window.goatcounter.count({ path: name, title: "My Janma Patrika", referrer: "", event: !!isEvent });
    } catch (e) { /* counting must never break the page */ }
  }

  function go(view, tab) {
    state.view = view;
    if (tab) state.tab = tab;
    track("/" + view + (view === "app" ? "/" + state.tab : ""));
    render();
    window.scrollTo(0, 0);
    app.focus({ preventScroll: true });
  }

  /* ---------- calculation ---------- */

  function calculate() {
    var f = state.form;
    var body = {
      birth_date: f.birth_date,
      birth_time: f.birth_time.length === 5 ? f.birth_time + ":00" : f.birth_time,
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
      state.lessons = null;
      track("chart-created", true);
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

  var TABS = [["dashboard", "Dashboard"], ["kundli", "My Kundli"], ["planets", "Planetary Positions"], ["dasha", "Dasha"],
    ["ask", "Ask My Astrologer"], ["learn", "Learn Jyotisha"], ["settings", "Settings"]];

  function renderNav() {
    nav.textContent = "";
    var show = state.view === "app" && state.record;
    nav.hidden = !show;
    if (!show) return;
    TABS.forEach(function (t) {
      nav.appendChild(el("button", {
        type: "button", text: t[1], "aria-current": state.tab === t[0] ? "page" : null,
        onclick: function () { go("app", t[0]); }
      }));
    });
  }

  /* ---------- views ---------- */

  var LIFE_AREAS = ["Health", "Wealth", "Career", "Education", "Higher studies", "Fortune and luck", "Effort and courage",
    "Love", "Marriage", "Friends", "Parents", "Children", "Home", "Struggles", "Travel abroad", "Spiritual life"];

  function viewLanding() {
    var saved = !!state.record;
    function openChart() { saved ? go("app", "dashboard") : go("form"); }
    function cta(cls) {
      return el("button", { class: cls || "btn", type: "button", "data-action": "start",
        text: saved ? "Open my birth chart" : "Create my birth chart", onclick: openChart });
    }
    function step(n, title, text) {
      return el("li", { class: "step" }, el("span", { class: "step-n", "aria-hidden": "true", text: String(n) }),
        el("div", null, el("h3", { text: title }), el("p", { text: text })));
    }
    var sampleSlot = el("div", { class: "kundli-wrap", id: "sample-chart" });
    if (state.sample) {
      sampleSlot.appendChild(kundli(state.sample.record, function () {}, 1, state.sample));
    } else {
      sampleSlot.appendChild(el("p", { class: "muted small", style: "text-align:center;padding:2rem 0", text: "Loading the sample chart" }));
    }
    return [
      state.startError ? el("div", { class: "notice error", role: "alert", style: "margin-bottom:1rem" },
        el("span", { text: state.startError + " " }),
        el("button", { class: "link-btn", type: "button", text: "Try again", onclick: function () { state.startError = null; openSaved(); } })) : null,
      el("section", { class: "hero" },
        el("div", { class: "eyebrow", text: "South Indian Vedic Astrology" }),
        el("h1", { text: "Your birth chart, explained in plain English" }),
        el("p", { class: "lead", text: "Enter your date, place and time of birth. See your Rashi, Nakshatra, Kundli and Dasha periods, with readings for every area of life." }),
        el("div", { class: "actions" }, cta(),
          el("button", { class: "btn secondary", type: "button", text: "See a sample chart",
            onclick: function () { document.getElementById("sample").scrollIntoView({ behavior: "smooth" }); } })
        ),
        el("ul", { class: "trust" },
          el("li", { text: "Free" }), el("li", { text: "No sign up" }), el("li", { text: "Only 3 details needed" }), el("li", { text: "Nothing stored on our servers" }))
      ),
      el("section", { "aria-labelledby": "how-title" },
        el("h2", { id: "how-title", class: "center-title", text: "How it works" }),
        el("ol", { class: "steps" },
          step(1, "Enter three details", "Your date, place and time of birth. Nothing else is asked for."),
          step(2, "Check your birth star", "Confirm your Rashi, Nakshatra and Lagna against what your family already knows."),
          step(3, "Explore your reading", "Open your Kundli, your Dasha periods and plain readings, or ask your own question.")
        )
      ),
      el("section", { class: "grid two", id: "sample", style: "margin-top:2rem" },
        el("div", { class: "card" },
          el("h2", { text: "A sample chart" }),
          sampleSlot,
          el("p", { class: "muted small", style: "text-align:center;margin:.75rem 0 0",
            text: (state.sample ? state.sample.label + ". " : "") + "An invented birth, calculated live by the same engine that will draw your chart. The shaded box is the Lagna." })
        ),
        el("div", { class: "card" },
          el("h2", { text: "What you will get" }),
          el("ul", { class: "ticks" },
            el("li", { text: "Your Janma Rashi, Nakshatra, Pada and Lagna" }),
            el("li", { text: "Your South Indian Kundli, with Navamsa and 11 more divisional charts" }),
            el("li", { text: "Every planet's position in one clear table" }),
            el("li", { text: "Your Mahadasha, Antardasha and Pratyantardasha dates" }),
            el("li", { text: "Plain readings for 16 areas of life" }),
            el("li", { text: "Answers to your own questions, drawn from your chart" }),
            el("li", { text: "Your Kundli as a PDF to keep" })
          ),
          el("div", { class: "area-tags", "aria-label": "Areas of life covered" }, LIFE_AREAS.map(function (a) { return el("span", { text: a }); })),
          el("div", { class: "actions" }, cta())
        )
      ),
      el("section", { class: "grid two", id: "explore", style: "margin-top:1.25rem" },
        el("div", { class: "card" },
          el("h2", { text: "How this chart is calculated" }),
          el("ul", { class: "convention-list" },
            convRow("Tradition", "South Indian Parashari"),
            convRow("Zodiac", "Sidereal"),
            convRow("Ayanamsha", "Lahiri"),
            convRow("Houses", "Whole sign from the Lagna"),
            convRow("Lunar mansions", "27 Nakshatras"),
            convRow("Primary timing system", "Vimshottari Dasha"),
            convRow("Astronomy", "Swiss Ephemeris")
          ),
          el("p", { class: "muted small", text: "Every chart shows these settings. Ayanamsha and node type can be changed in Settings." })
        ),
        el("div", { class: "card" },
          el("h2", { text: "What to expect" }),
          el("p", { text: "The positions of the Sun, the Moon and the planets are astronomy. They are calculated precisely and tested against independent references." }),
          el("p", { text: "The readings are traditional interpretation. They come from commonly taught rules, and each one shows what in the chart supports it and what counts against it." }),
          el("div", { class: "notice" },
            el("h3", { text: "An educational tool" }),
            el("span", { text: "Astrology is a traditional system of interpretation. It is not scientifically established prediction. Readings here never guarantee an event, and have not yet been reviewed by practicing astrologers." })
          )
        )
      )
    ];
  }
  function convRow(k, v) { return el("li", null, el("span", { text: k }), el("span", { text: v })); }

  function viewForm() {
    var f = state.form;
    var errorBox = el("div", { class: "notice error", role: "alert", hidden: true });
    var foldBox = el("div", { class: "field", hidden: true });
    var submit = el("button", { class: "btn", type: "submit" }, "Calculate my chart");

    var today = new Date(), pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var todayIso = today.getFullYear() + "-" + pad(today.getMonth() + 1) + "-" + pad(today.getDate());
    var dateInput = el("input", { type: "date", id: "bdate", required: true, value: f.birth_date, min: "1201-01-01", max: todayIso,
      onchange: function (e) { f.birth_date = e.target.value; f.fold = null; foldBox.hidden = true; } });
    var timeInput = el("input", { type: "time", id: "btime", required: true, step: "60", value: f.birth_time,
      onchange: function (e) { f.birth_time = e.target.value; f.fold = null; foldBox.hidden = true; } });

    var placeSlot = el("div");
    var manual = { open: false };

    function drawPlace() {
      placeSlot.textContent = "";
      if (f.place) {
        placeSlot.appendChild(el("div", { class: "chosen-place" },
          el("div", null,
            el("strong", { text: placeLabel(f.place) }),
            el("div", { class: "small muted", text: "Latitude " + f.place.latitude.toFixed(4) + ", longitude " + f.place.longitude.toFixed(4) +
              (f.place.timezone_id ? " · " + f.place.timezone_id : "") })
          ),
          el("button", { class: "link-btn", type: "button", text: "Change", onclick: function () { f.place = null; drawPlace(); } })
        ));
        return;
      }
      if (manual.open) { placeSlot.appendChild(manualFields()); return; }
      var list = el("ul", { class: "suggestions", hidden: true });
      var timer = null, seq = 0;
      var input = el("input", { type: "text", id: "bplace", autocomplete: "off", placeholder: "Start typing a city, for example Mysuru",
        "aria-describedby": "place-hint", maxlength: "80",
        oninput: function (e) {
          var q = e.target.value.trim();
          window.clearTimeout(timer);
          if (q.length < 2) { list.hidden = true; return; }
          timer = window.setTimeout(function () {
            var mine = ++seq;
            api("/v1/locations/search?prefix=true&limit=8&q=" + encodeURIComponent(q)).then(function (res) {
              if (mine !== seq) return;
              list.textContent = "";
              if (!res.candidates.length) {
                list.appendChild(el("li", { class: "small muted", style: "padding:.6rem .75rem", text: "No city found with that name. Try a nearby larger city, or enter coordinates below." }));
              }
              res.candidates.forEach(function (p) {
                list.appendChild(el("li", null, el("button", { type: "button",
                  onclick: function () { f.place = p; drawPlace(); } },
                  placeLabel(p),
                  el("span", { class: "sub", text: p.timezone_id + " · " + p.latitude.toFixed(2) + ", " + p.longitude.toFixed(2) })
                )));
              });
              list.hidden = false;
            }).catch(function (err) {
              if (mine !== seq) return;
              list.textContent = "";
              list.appendChild(el("li", { class: "small", style: "padding:.6rem .75rem;color:#a3423a", text: err.message }));
              list.hidden = false;
            });
          }, 220);
        } });
      placeSlot.appendChild(input);
      placeSlot.appendChild(list);
      placeSlot.appendChild(el("button", { class: "link-btn small", type: "button", text: "My town is not listed. Enter coordinates.",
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
            f.place = { name: name.value.trim() || "Entered coordinates", admin1: "", country_name: "", latitude: la, longitude: lo, timezone_id: null };
            manual.open = false; drawPlace();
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
      if (!f.birth_date) { showError("Please choose the date of birth."); dateInput.focus(); return; }
      if (!/^\d{4}-\d{2}-\d{2}$/.test(f.birth_date)) { showError("Please enter the full date of birth, with a four digit year."); dateInput.focus(); return; }
      if (f.birth_date > todayIso) { showError("The date of birth is in the future. Please check the date."); dateInput.focus(); return; }
      if (f.birth_date < "1201-01-01") { showError("Dates from the year 1201 onward are supported. Please check the year of birth."); dateInput.focus(); return; }
      if (!f.place) { showError("Please choose the place of birth from the list."); return; }
      if (!f.birth_time) { showError("Please enter the time of birth."); timeInput.focus(); return; }
      submit.disabled = true;
      submit.textContent = "";
      append(submit, [el("span", { class: "spinner", "aria-hidden": "true" }), "Calculating"]);
      calculate().then(function () {
        state.confirmed = false; state.chat = []; state.varga = 1;
        go("confirm");
      }).catch(function (err) {
        submit.disabled = false; submit.textContent = "Calculate my chart";
        if (err.status === 409 && err.detail && err.detail.options) { showFoldChoice(err.detail.options); return; }
        showError(err.message + " Nothing was calculated. Please check the details and try again.");
      });
    } },
      el("div", { class: "field" },
        el("label", { for: "bdate" }, el("span", { class: "step-num", text: "1" }), "Date of birth"),
        dateInput
      ),
      el("div", { class: "field" },
        el("label", { for: "bplace" }, el("span", { class: "step-num", text: "2" }), "Place of birth"),
        placeSlot,
        el("p", { class: "hint", id: "place-hint", text: "The place sets the time zone used on that date and the rising sign." })
      ),
      el("div", { class: "field" },
        el("label", { for: "btime" }, el("span", { class: "step-num", text: "3" }), "Time of birth"),
        timeInput,
        el("p", { class: "hint", text: "Use the local clock time at the birthplace, as written on the birth record. The rising sign moves about one degree every four minutes, so accuracy matters." })
      ),
      foldBox,
      errorBox,
      el("div", { class: "actions" }, submit,
        el("button", { class: "btn quiet", type: "button", text: "Back", onclick: function () { state.record ? go("app") : go("landing"); } }))
    );
    drawPlace();

    return el("div", { class: "narrow" },
      el("h2", { text: "Your birth details" }),
      el("p", { class: "muted", text: "Three details are all the engine needs. You can correct them at any time. No name, email or phone number is asked for." }),
      form
    );
  }

  function identityTiles(rec) {
    var b = rec.birth_identity;
    function tile(k, v, s) {
      return el("div", { class: "tile" }, el("div", { class: "k", text: k }), el("div", { class: "v", text: v }), s ? el("div", { class: "s", text: s }) : null);
    }
    return el("div", { class: "identity" },
      tile("Janma Rashi", b.janma_rashi, b.janma_rashi_english + " · Moon sign"),
      tile("Janma Nakshatra", b.janma_nakshatra, "Birth star"),
      tile("Pada", String(b.nakshatra_pada), "Quarter of the Nakshatra"),
      tile("Nakshatra lord", b.nakshatra_lord, "Ruling planet of the star"),
      tile("Lagna", b.lagna, b.lagna_english + " · " + b.lagna_degrees)
    );
  }

  function birthSummary(rec) {
    var rt = rec.resolved_time;
    return el("dl", { class: "kv" },
      el("dt", { text: "Date" }), el("dd", { text: niceDate(rec.input.birth_date) }),
      el("dt", { text: "Local time" }), el("dd", { text: niceTime(rec.input.birth_time) }),
      el("dt", { text: "Place" }), el("dd", { text: rec.input.place_name || (rec.input.latitude + ", " + rec.input.longitude) }),
      el("dt", { text: "Time zone" }), el("dd", { text: rt.timezone_id + ", UTC" + rt.utc_offset + " " + rt.zone_abbreviation + (rt.dst_in_effect ? " (daylight saving time)" : "") }),
      el("dt", { text: "Universal time" }), el("dd", { text: rt.utc.replace("T", " ").replace("+00:00", " UTC") })
    );
  }

  function conventions(rec) {
    var c = rec.config;
    return el("dl", { class: "kv" },
      el("dt", { text: "Tradition" }), el("dd", { text: "South Indian Parashari" }),
      el("dt", { text: "Zodiac" }), el("dd", { text: "Sidereal" }),
      el("dt", { text: "Ayanamsha" }), el("dd", { text: (AYANAMSHA_LABEL[c.ayanamsha] || c.ayanamsha) + ", " + rec.ayanamsha_dms }),
      el("dt", { text: "Rahu and Ketu" }), el("dd", { text: c.node_type === "mean" ? "Mean node" : "True node" }),
      el("dt", { text: "Houses" }), el("dd", { text: "Whole sign, counted from the Lagna" }),
      el("dt", { text: "Ephemeris" }), el("dd", { text: "Swiss Ephemeris " + rec.ephemeris.library_version })
    );
  }

  function warningsBox(rec) {
    if (!rec.warnings || !rec.warnings.length) return null;
    return el("div", { class: "notice warn" },
      el("h3", { text: "Worth double checking" }),
      el("ul", null, rec.warnings.map(function (w) { return el("li", { text: w }); }))
    );
  }

  function viewConfirm() {
    var rec = state.record;
    if (!rec) return viewForm();
    return el("div", { class: "narrow" },
      el("h2", { text: "Does this look like you?" }),
      el("p", { class: "muted", text: "These values were calculated from the details you entered. If your family already knows your Rashi and Nakshatra, compare them here before continuing." }),
      el("div", { class: "card" }, identityTiles(rec)),
      el("div", { class: "card" }, el("h3", { text: "Birth details as understood" }), birthSummary(rec)),
      warningsBox(rec) ? el("div", { style: "margin-top:1.25rem" }, warningsBox(rec)) : null,
      el("div", { class: "card" }, el("h3", { text: "Calculation conventions" }), conventions(rec)),
      el("p", { class: "small muted", style: "margin-top:1rem", text: "Confirming only records that you have checked these values. If something differs from a family horoscope, the engine does not change the chart to match. It helps you look for the cause, such as the birth time, the time zone on that date, or a different ayanamsha." }),
      el("div", { class: "actions" },
        el("button", { class: "btn", type: "button", text: "Confirm and generate my Kundli", onclick: function () { state.confirmed = true; save(); go("app", "dashboard"); } }),
        el("button", { class: "btn secondary", type: "button", text: "Something is incorrect. Review my birth details", onclick: function () { go("form"); } })
      )
    );
  }

  function kundli(rec, onSelect, vargaNum, source) {
    var v = vargaNum || 1;
    var bundle = source || state.bundle;
    var varga = bundle.vargas[String(v)];
    var place = varga.placements;
    var byRashi = {};
    points(rec).forEach(function (p) { (byRashi[place[p.name]] = byRashi[place[p.name]] || []).push(p); });
    var names = state.signNames || signNamesFrom(rec);
    var grid = el("div", { class: "kundli", role: "group", "aria-label": "South Indian birth chart. Signs are fixed in place. Select a planet for details." });
    Object.keys(SIGN_CELLS).forEach(function (num) {
      var pos = SIGN_CELLS[num], n = +num;
      var isLagna = place.Lagna === n;
      var cell = el("div", { class: "sign" + (isLagna ? " lagna" : ""), style: "grid-row:" + pos[0] + ";grid-column:" + pos[1], "data-rashi": String(n) },
        el("div", { class: "sname", text: names[n] || "" }),
        el("div", { class: "bodies" }, (byRashi[n] || []).map(function (p) {
          var showRetro = p.retrograde === true && p.name !== "Rahu" && p.name !== "Ketu";
          return el("button", { class: "body-chip" + (p.name === "Lagna" ? " asc" : ""), type: "button", "data-point": p.name,
            "aria-pressed": state.selected === p.name ? "true" : "false",
            "aria-label": p.name + " in " + (names[n] || "") + (showRetro ? ", retrograde" : ""),
            onclick: function () { onSelect(p.name); } },
            ABBR[p.name] || p.name, showRetro ? el("sup", { text: "R" }) : null);
        }))
      );
      grid.appendChild(cell);
    });
    var b = rec.birth_identity, run = bundle.running, rt = rec.resolved_time;
    var hm = /^(\d{2}):(\d{2})/.exec(rec.input.birth_time || "");
    var clock = hm ? ((+hm[1] % 12 === 0 ? 12 : +hm[1] % 12) + "." + hm[2] + (+hm[1] < 12 ? " am" : " pm")) : "";
    grid.appendChild(el("div", { class: "center" },
      el("div", { class: "t", text: varga.name + (v === 1 ? "" : " D" + v) }),
      el("div", { class: "d", text: niceDate(rec.input.birth_date) + (clock ? ", " + clock : "") }),
      el("div", { class: "d", text: (rec.input.place_name || "") }),
      el("div", { class: "d", text: "UTC" + rt.utc_offset + " " + rt.zone_abbreviation }),
      el("div", { class: "c-rule" }),
      el("div", { class: "d k", text: "Lagna " + (names[place.Lagna] || "") + (v === 1 ? " " + b.lagna_degrees.split("'")[0] + "'" : "") }),
      el("div", { class: "d k", text: "Rashi " + b.janma_rashi }),
      el("div", { class: "d k", text: b.janma_nakshatra + ", Pada " + b.nakshatra_pada }),
      run ? el("div", { class: "d k", text: "Dasha " + run.mahadasha.lord + " / " + run.antardasha.lord }) : null,
      el("div", { class: "d", text: (AYANAMSHA_LABEL[rec.config.ayanamsha] || rec.config.ayanamsha).split(" ")[0] + " ayanamsha" })
    ));
    return grid;
  }

  function pointDetail(rec, name) {
    var p = name === "Lagna" ? rec.lagna : rec.grahas[name];
    if (!p) return el("p", { class: "muted", text: "Select a planet in the chart to see its details." });
    var motion = p.name === "Lagna" ? null
      : (p.name === "Rahu" || p.name === "Ketu") ? "Always moves backward through the zodiac"
      : p.retrograde === true ? "Retrograde" : p.retrograde === false ? "Direct" : null;
    return el("div", { class: "detail-panel" },
      el("div", { class: "v", text: p.name === "Lagna" ? "Lagna (Ascendant)" : p.name }),
      el("dl", { class: "kv", style: "margin-top:.6rem" },
        el("dt", { text: "Sign" }), el("dd", { text: p.rashi + " (" + p.rashi_english + ")" }),
        el("dt", { text: "Degree in sign" }), el("dd", { text: p.degrees_in_rashi_dms }),
        el("dt", { text: "Nakshatra" }), el("dd", { text: p.nakshatra + ", Pada " + p.pada }),
        el("dt", { text: "Nakshatra lord" }), el("dd", { text: p.nakshatra_lord }),
        el("dt", { text: "House" }), el("dd", { text: String(p.house) }),
        motion ? el("dt", { text: "Motion" }) : null, motion ? el("dd", { text: motion }) : null,
        el("dt", { text: "Full longitude" }), el("dd", { text: p.longitude_dms })
      )
    );
  }

  function planetTable(rec) {
    var cols = ["Planet", "Sign", "Degree", "Nakshatra", "Pada", "Nakshatra lord", "House", "Motion", "Dignity", "Rules houses", "Notes"];
    var facts = state.bundle.analysis.planets;
    return el("div", { class: "table-scroll" }, el("table", { class: "planets" },
      el("thead", null, el("tr", null, cols.map(function (c) { return el("th", { scope: "col", text: c }); }))),
      el("tbody", null, points(rec).map(function (p) {
        var motion = p.name === "Lagna" ? el("span", { class: "muted", text: "–" })
          : (p.name === "Rahu" || p.name === "Ketu") ? el("span", { class: "muted small", text: "Backward" })
          : p.retrograde ? el("span", { class: "tag retro", text: "Retrograde" }) : el("span", { class: "tag", text: "Direct" });
        return el("tr", null,
          el("td", { class: "name", "data-label": "Planet", text: p.name }),
          el("td", { "data-label": "Sign", text: p.rashi }),
          el("td", { "data-label": "Degree", text: p.degrees_in_rashi_dms }),
          el("td", { "data-label": "Nakshatra", text: p.nakshatra }),
          el("td", { "data-label": "Pada", text: String(p.pada) }),
          el("td", { "data-label": "Nakshatra lord", text: p.nakshatra_lord }),
          el("td", { "data-label": "House", text: String(p.house) }),
          el("td", { "data-label": "Motion" }, motion),
          el("td", { "data-label": "Dignity", text: facts[p.name] ? facts[p.name].dignity.status : "\u2013" }),
          el("td", { "data-label": "Rules houses", text: facts[p.name] && facts[p.name].owns_houses ? facts[p.name].owns_houses.join(", ") : "\u2013" }),
          el("td", { "data-label": "Notes", text: facts[p.name] ? planetNotes(facts[p.name]) : "\u2013" })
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
    return n.length ? n.join(". ") : "\u2013";
  }

  var GLOSSARY = [
    ["Rashi (sign)", "One of twelve equal 30 degree divisions of the zodiac. Jyotisha uses the sidereal zodiac, which is measured against the fixed stars."],
    ["Janma Rashi", "The sign the Moon occupied at birth. In Indian tradition this is what most people mean by their Rashi."],
    ["Nakshatra and Pada", "The zodiac is also divided into 27 Nakshatras of 13 degrees 20 minutes each. Every Nakshatra has four quarters called Padas. Your Janma Nakshatra is the one the Moon occupied at birth."],
    ["Nakshatra lord", "Each Nakshatra is assigned one of nine ruling planets. This lord is the starting point of the Vimshottari Dasha timing system."],
    ["Lagna (Ascendant)", "The sign rising on the eastern horizon at the moment and place of birth. It changes roughly every two hours, which is why birth time matters."],
    ["House", "The Lagna sign is the first house, the next sign is the second house, and so on through twelve. This is the whole sign method."],
    ["Retrograde", "Seen from Earth, a planet sometimes appears to move backward against the stars. That apparent motion is called retrograde. The Sun and Moon are never retrograde."],
    ["Rahu and Ketu", "The two points where the Moon's path crosses the Sun's path. They are always exactly opposite each other."],
    ["Dignity", "How comfortable a planet is in its sign. Exalted and own sign are strong. Debilitated is weak. Friend's, neutral and enemy's sign come from the natural relationship between the planet and the lord of the sign."],
    ["Combust", "A planet very close to the Sun in longitude. Tradition reads it as weakened. The distance allowed differs by planet."],
    ["Vargottama", "A planet in the same sign in both the Rashi chart and the Navamsa chart. Tradition reads this as added strength."],
    ["Rules houses", "The houses whose signs the planet owns for this Lagna. A planet carries the affairs of those houses to the house where it sits."],
    ["Ayanamsha", "The angle between the tropical zodiac used in Western astrology and the sidereal zodiac used in Jyotisha. Different schools use slightly different values. This application defaults to Lahiri."]
  ];
  function glossary() {
    return el("div", null, GLOSSARY.map(function (g) {
      return el("details", { class: "gloss" }, el("summary", { text: g[0] }), el("p", { text: g[1] }));
    }));
  }

  function featureStatus() {
    var items = [
      ["Birth identity and confirmation", true], ["South Indian Rashi chart", true], ["Planetary positions", true],
      ["Navamsa and 11 other divisional charts", true], ["Vimshottari Dasha explorer", true],
      ["Dignity, combustion, aspects and yogas", true], ["Transits and Sade Sati", true],
      ["Ask My Astrologer", true], ["Download Kundli as PDF", true], ["Learn Jyotisha", true],
      ["Review by practicing astrologers", false], ["Verified classical verse citations", false]
    ];
    return el("ul", { class: "status-list" }, items.map(function (i) {
      return el("li", null, el("span", { text: i[0] }), el("span", { class: "pill " + (i[1] ? "ready" : "later"), text: i[1] ? "Available" : "Not done yet" }));
    }));
  }

  var EXPLORE = [["Full reading", "Give me my full reading"], ["Health", "Tell me about my health"],
    ["Wealth", "How is my wealth and finances?"], ["Career", "Tell me about my career"], ["Education", "Tell me about my education"],
    ["Love", "Tell me about love and relationships"], ["Marriage", "When is my marriage window and what kind of partner?"],
    ["Children", "Tell me about children"], ["Parents", "Tell me about my parents"], ["Luck", "Tell me about my fortune and luck"],
    ["Next 5 years", "What does the next five years look like?"]];

  function askAbout(question) { go("app", "ask"); sendQuestion(question); }

  function tabDashboard(rec) {
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Welcome" }),
        el("span", { class: "muted small", text: niceDate(rec.input.birth_date) + " · " + (rec.input.place_name || "") })),
      el("div", { class: "kind-label", text: "Calculated from your birth details" }),
      el("div", { class: "card" }, identityTiles(rec)),
      el("div", { class: "grid two", style: "margin-top:1.25rem" },
        el("div", { class: "card" },
          el("h3", { text: "Your Kundli" }),
          el("div", { class: "kundli-wrap" }, kundli(rec, function (n) { state.selected = n; go("app", "kundli"); })),
          el("div", { class: "actions" },
            downloadButton("btn"),
            el("button", { class: "btn quiet", type: "button", text: "Open My Kundli", onclick: function () { go("app", "kundli"); } }),
            el("button", { class: "btn quiet", type: "button", text: "Planetary positions", onclick: function () { go("app", "planets"); } }))
        ),
        el("div", null,
          runningCard(),
          el("div", { class: "card" }, el("h3", { text: "Birth details" }), birthSummary(rec))
        )
      ),
      el("div", { class: "kind-label interp", style: "margin-top:1.5rem", text: "Traditional interpretation" }),
      el("div", { class: "card", id: "explore-card" },
        el("h3", { text: "Explore your reading" }),
        el("p", { class: "small muted", text: "Pick an area of life for a plain reading from your chart. Each one shows what helps, what to watch and when it comes into focus." }),
        el("div", { class: "chips" }, EXPLORE.map(function (x) {
          return el("button", { class: "chip", type: "button", text: x[0], onclick: function () { askAbout(x[1]); } });
        })),
        el("p", { class: "small muted", style: "margin:1rem 0 0", text: "Readings follow commonly taught traditional rules. They are for learning and reflection, and are not predictions." })
      ),
      warningsBox(rec) ? el("div", { style: "margin-top:1.25rem" }, warningsBox(rec)) : null
    ];
  }

  function tabKundli(rec) {
    var detail = el("div", { class: "card", "aria-live": "polite" });
    var wrap = el("div", { class: "kundli-wrap" });
    var info = el("div");
    var chips = el("div", { class: "chips", role: "group", "aria-label": "Divisional chart" });
    var order = [1, 9, 2, 3, 4, 7, 10, 12, 16, 20, 24, 30, 60];
    function draw() {
      wrap.textContent = ""; detail.textContent = ""; info.textContent = ""; chips.textContent = "";
      var v = state.bundle.vargas[String(state.varga)];
      order.forEach(function (n) {
        chips.appendChild(el("button", { class: "chip", type: "button", "data-varga": String(n), "aria-pressed": state.varga === n ? "true" : "false",
          text: "D" + n + " " + state.bundle.vargas[String(n)].name, onclick: function () { state.varga = n; draw(); } }));
      });
      wrap.appendChild(kundli(rec, function (n) { state.selected = n; draw(); }, state.varga));
      detail.appendChild(pointDetail(rec, state.selected));
      if (state.varga !== 1) {
        var names = state.signNames || {};
        detail.appendChild(el("p", { class: "small", style: "margin-top:.75rem", text: "In the " + v.name + " chart (D" + state.varga + ") this point is in " + (names[v.placements[state.selected]] || "sign " + v.placements[state.selected]) + "." }));
      }
      append(info, [
        el("h3", { text: v.name + " (D" + state.varga + ")" }),
        el("p", { class: "small", text: "Traditionally used for. " + v.area + "." }),
        el("p", { class: "small muted", text: "How it is calculated. " + v.method }),
        v.birth_time_warning ? el("div", { class: "notice warn small", text: v.birth_time_warning }) : null
      ]);
    }
    draw();
    return [
      el("div", { class: "section-title" }, el("h2", { text: "My Kundli" }), el("span", { class: "muted small", text: "South Indian style. Signs stay fixed and the planets move." })),
      el("div", { class: "card", style: "margin-bottom:1.25rem" }, chips,
        el("div", { class: "actions", style: "margin-top:1rem" }, downloadButton("btn"),
          el("span", { class: "small muted", style: "align-self:center", text: "Saves a PDF with your charts, planets, Dasha periods and reading to your Downloads folder." }))),
      el("div", { class: "grid two" },
        el("div", { class: "card" }, wrap,
          el("div", { class: "legend" }, Object.keys(ABBR).map(function (k) {
            return el("span", null, el("b", { text: ABBR[k] }), " " + (k === "Lagna" ? "Lagna" : k));
          })),
          el("p", { class: "small muted", style: "text-align:center;margin:.75rem 0 0", text: "The shaded box with the gold corner is the Lagna. A small R marks a retrograde planet." })
        ),
        el("div", null, detail, el("div", { class: "card" }, info),
          el("div", { class: "card" }, el("h3", { text: "Reading the chart" }),
            el("p", { class: "small", text: "Meena (Pisces) is always the top left box and the signs run clockwise from there. Find the Lagna box, call it the first house, and count clockwise to find the other houses." })))
      ),
      el("div", { class: "card", style: "margin-top:1.25rem" }, el("h3", { text: "All positions" }), planetTable(rec))
    ];
  }

  function tabPlanets(rec) {
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Planetary Positions" }),
        el("span", { class: "muted small", text: "Sidereal, " + (AYANAMSHA_LABEL[rec.config.ayanamsha] || rec.config.ayanamsha) })),
      el("div", { class: "card" }, planetTable(rec)),
      el("div", { class: "card" }, el("h3", { text: "What these terms mean" }), glossary()),
      el("p", { class: "small muted", style: "margin-top:1rem", text: "No dignity is assigned to Rahu and Ketu because schools differ. Dignity uses natural relationships only." })
    ];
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
            el("p", { class: "hint", text: "Lahiri is the default. Changing this shifts every position by the same small amount and can change a sign or Nakshatra near a boundary." })),
          el("div", { class: "field" }, el("label", { for: "set-node", text: "Rahu and Ketu" }),
            select("set-node", state.config.node_type, [["mean", "Mean node"], ["true", "True node"]],
              function (e) { state.config.node_type = e.target.value; recalc(); })),
          status,
          el("h3", { text: "Conventions in use", style: "margin-top:1rem" }), conventions(rec),
          el("p", { class: "small muted", style: "margin-top:.75rem;overflow-wrap:anywhere", text: "Calculation fingerprint " + rec.fingerprint.slice(0, 16) })
        ),
        el("div", null,
          el("div", { class: "card" },
            el("h3", { text: "Your birth details" }), birthSummary(rec),
            el("div", { class: "actions" },
              el("button", { class: "btn quiet", type: "button", text: "Edit birth details", onclick: function () { go("form"); } }),
              el("button", { class: "btn danger", type: "button", text: "Delete my birth details", onclick: function () {
                clearSaved();
                state.record = null; state.bundle = null; state.chat = []; state.lessons = null; state.lastBody = null; state.varga = 1;
                state.confirmed = false; state.selected = "Moon";
                state.form = { birth_date: "", birth_time: "", place: null, fold: null };
                go("landing");
              } }))
          ),
          el("div", { class: "card" },
            el("h3", { text: "Privacy" }),
            el("p", { class: "small", text: "Your birth details are kept only in this browser on this device, so that the chart opens again next time. They are sent to the calculation engine to compute the chart and answer questions, and are not stored there. Questions and answers are not saved anywhere and disappear when the page is closed. Nothing is sent to any AI service. Deleting removes your details from this browser." })
          ),
          el("div", { class: "card" }, el("h3", { text: "What is available in this beta" }), featureStatus()),
          el("div", { class: "card" },
            el("h3", { text: "Beta feedback" }),
            el("p", { class: "small", text: "Found an unexpected result, a confusing term or a display problem? Suggestions are welcome too." }),
            el("p", { class: "small muted", text: "Feedback is posted on a public page. Please describe the problem without including anyone's birth details." }),
            el("a", { class: "btn quiet", href: FEEDBACK_URL, target: "_blank", rel: "noopener", text: "Send feedback" })
          )
        )
      )
    ];
  }

  function runningCard() {
    var r = state.bundle.running;
    if (!r) return el("div", { class: "card" }, el("h3", { text: "Current Dasha" }), el("p", { class: "small muted", text: "Today falls outside the 120 year cycle calculated for this chart." }));
    function row(k, x) { return [el("dt", { text: k }), el("dd", { text: x.lord + ", until " + fmtDay(x.end) })]; }
    return el("div", { class: "card", id: "running-card" },
      el("h3", { text: "Current Dasha" }),
      el("dl", { class: "kv" }, row("Mahadasha", r.mahadasha), row("Antardasha", r.antardasha), row("Pratyantardasha", r.pratyantardasha)),
      el("div", { class: "actions", style: "margin-top:1rem" },
        el("button", { class: "btn quiet", type: "button", text: "Open Dasha timeline", onclick: function () { go("app", "dasha"); } }),
        el("button", { class: "btn quiet", type: "button", text: "Ask a question", onclick: function () { go("app", "ask"); } })));
  }

  function tabDasha(rec) {
    var b = state.bundle, d = b.dasha, r = b.running, now = new Date(b.as_of);
    var bal = d.balance_at_birth.as_years_months_days;
    function isNow(x) { return new Date(x.start) <= now && now < new Date(x.end); }
    function line(label, x, cls) {
      return el("span", { class: "dline " + (cls || "") }, el("b", { text: label }), el("span", { class: "muted", text: fmtDay(x.start) + " to " + fmtDay(x.end) }),
        isNow(x) ? el("span", { class: "pill ready", text: "Now" }) : null);
    }
    var tree = el("div", { class: "dasha-tree" }, d.mahadashas.map(function (md) {
      if (new Date(md.end) <= new Date(d.birth)) return null;
      var body = el("div", { class: "dasha-children" });
      var det = el("details", { class: "dasha-md", "data-lord": md.lord, open: isNow(md) },
        el("summary", null, line(md.lord + " Mahadasha (" + md.years + " years)", md)), body);
      function fill() {
        if (body.childNodes.length) return;
        md.antardashas.forEach(function (ad) {
          if (new Date(ad.end) <= new Date(d.birth)) return;
          var pbody = el("div", { class: "dasha-children" });
          var adet = el("details", { class: "dasha-ad", open: false }, el("summary", null, line(md.lord + " / " + ad.lord, ad)), pbody);
          adet.addEventListener("toggle", function () {
            if (!adet.open || pbody.childNodes.length) return;
            ad.pratyantardashas.forEach(function (pd) { pbody.appendChild(el("div", { class: "dasha-pd" }, line(md.lord + " / " + ad.lord + " / " + pd.lord, pd))); });
          });
          body.appendChild(adet);
        });
      }
      det.addEventListener("toggle", function () { if (det.open) fill(); });
      if (isNow(md)) fill();
      return det;
    }));
    var t = b.transits;
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Vimshottari Dasha" }),
        el("span", { class: "muted small", text: "Year of " + d.year_days + " days. Dates are calculated boundaries, not events." })),
      el("div", { class: "grid two" },
        runningCard(),
        el("div", { class: "card" }, el("h3", { text: "At birth" }),
          el("dl", { class: "kv" },
            el("dt", { text: "Birth star" }), el("dd", { text: d.birth_nakshatra }),
            el("dt", { text: "First Mahadasha" }), el("dd", { text: d.starting_lord }),
            el("dt", { text: "Balance at birth" }), el("dd", { text: bal[0] + " years, " + bal[1] + " months, " + bal[2] + " days" })),
          el("p", { class: "small muted", style: "margin-top:.75rem", text: "The starting period comes from the lord of the Moon's Nakshatra. The balance is the unfinished share of that Nakshatra." }))
      ),
      el("div", { class: "card", style: "margin-top:1.25rem" }, el("h3", { text: "Next five years" }),
        el("table", { class: "planets", id: "outlook-table" },
          el("thead", null, el("tr", null, ["Mahadasha", "Antardasha", "From", "To", ""].map(function (c) { return el("th", { scope: "col", text: c }); }))),
          el("tbody", null, b.upcoming.map(function (u) {
            return el("tr", null, el("td", { class: "name", "data-label": "Mahadasha", text: u.mahadasha }), el("td", { "data-label": "Antardasha", text: u.antardasha }),
              el("td", { "data-label": "From", text: fmtDay(u.start) }), el("td", { "data-label": "To", text: fmtDay(u.end) }),
              el("td", { "data-label": "Status" }, u.is_current ? el("span", { class: "pill ready", text: "Now" }) : el("span", { class: "muted", text: "–" })));
          })))),
      el("div", { class: "card" }, el("h3", { text: "Full 120 year timeline" }),
        el("p", { class: "small muted", text: "Open a Mahadasha to see its Antardashas. Open an Antardasha to see its Pratyantardashas." }), tree),
      el("div", { class: "card" }, el("h3", { text: "Transits today" }),
        el("p", { class: "small muted", text: "Transits are calculated separately from the birth chart and from the Dasha." }),
        el("dl", { class: "kv" }, ["Saturn", "Jupiter", "Rahu", "Ketu"].map(function (n) {
          var x = t.positions[n];
          return [el("dt", { text: n }), el("dd", { text: x.sign + ", the " + ordinal(x.house_from_moon) + " from your Moon and the " + ordinal(x.house_from_lagna) + " from your Lagna" })];
        }), el("dt", { text: "Sade Sati" }), el("dd", { text: t.sade_sati.active ? "Active, " + t.sade_sati.phase : "Not active" })),
        el("h3", { text: "Upcoming sign changes", style: "margin-top:1rem" }),
        el("ul", { class: "small" }, t.ingresses.slice(0, 12).map(function (i) { return el("li", { text: i.planet + " enters " + i.enters + " on " + fmtDay(i.at) }); })))
    ];
  }

  function answerNode(a) {
    var box = el("div", { class: "msg bot" });
    box.appendChild(el("div", { class: "msg-head" }, el("strong", { text: a.title }),
      a.rating ? el("span", { class: "pill " + (/^(Favourable|Fairly)/.test(a.rating) ? "ready" : "later"), text: a.rating }) : null));
    box.appendChild(el("p", { class: "direct", text: a.direct_answer }));
    var blocks = (a.plain_answer && a.plain_answer.length) ? a.plain_answer
      : (a.sections || []).map(function (sec) { return { heading: sec.title, points: sec.items }; });
    blocks.forEach(function (blk) {
      box.appendChild(el("div", { class: "plain-block" }, el("h3", { text: blk.heading }),
        blk.points.length === 1 ? el("p", { text: blk.points[0] }) : el("ul", null, blk.points.map(function (t) { return el("li", { text: t }); }))));
    });
    (a.tables || []).forEach(function (t) {
      box.appendChild(el("div", { class: "plain-block" }, el("h3", { text: t.title }),
        el("table", { class: "planets data" },
          el("thead", null, el("tr", null, t.columns.map(function (c) { return el("th", { scope: "col", text: c }); }))),
          el("tbody", null, t.rows.map(function (row) {
            return el("tr", { class: row[row.length - 1] === "Now" || row[1] === "Now" ? "now" : "" }, row.map(function (cell, i) {
              return el("td", { class: i === 0 ? "name" : "", "data-label": t.columns[i] || "Status" },
                cell === "Now" ? el("span", { class: "pill ready", text: "Now" }) : cell);
            }));
          }))),
        t.note ? el("p", { class: "small muted", text: t.note }) : null));
    });
    if (a.windows && a.windows.length) {
      box.appendChild(el("div", { class: "plain-block" }, el("h3", { text: "Timing windows" }),
        el("table", { class: "planets windows" },
          el("thead", null, el("tr", null, ["Period", "From", "To", "Age", "Strength", ""].map(function (c) { return el("th", { scope: "col", text: c }); }))),
          el("tbody", null, a.windows.map(function (w) {
            return el("tr", { class: w.status === "past" ? "past" : "" },
              el("td", { class: "name", "data-label": "Period", text: w.mahadasha + " / " + w.antardasha }),
              el("td", { "data-label": "From", text: fmtDay(w.start) }), el("td", { "data-label": "To", text: fmtDay(w.end) }),
              el("td", { "data-label": "Age", text: w.age_from + " to " + w.age_to }),
              el("td", { "data-label": "Strength", text: w.strength }),
              el("td", { "data-label": "Status" }, w.status === "now" ? el("span", { class: "pill ready", text: "Now" }) : el("span", { class: "muted small", text: w.status === "past" ? "Past" : "Ahead" })));
          }))),
        el("p", { class: "small muted", text: "Period shows the main period and sub period. Stronger means both belong to planets tied to this subject." })));
    }
    var note = "Traditional interpretation for learning and reflection. Not a prediction, a guarantee or professional advice.";
    if (a.topic === "health") note = "This is not medical advice and nothing here diagnoses a condition. Please see a doctor for any health concern. " + note;
    if (a.topic === "wealth") note = "This is not financial or investment advice. " + note;
    box.appendChild(el("p", { class: "small muted answer-note", text: note }));
    return box;
  }

  function downloadKundli(btn) {
    if (!state.lastBody || btn.disabled) return;
    var label = btn.textContent;
    btn.disabled = true; btn.textContent = "Preparing your Kundli";
    fetch("/v1/report.pdf", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(state.lastBody) })
      .then(function (res) { if (!res.ok) throw new Error("The Kundli could not be prepared (" + res.status + "). Please try again."); return res.blob(); })
      .then(function (blob) {
        var url = URL.createObjectURL(blob);
        var a = el("a", { href: url, download: "my-janma-patrika.pdf" });
        document.body.appendChild(a); a.click(); a.remove();
        window.setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
        track("kundli-downloaded", true);
        btn.textContent = "Downloaded. Check your Downloads folder";
        window.setTimeout(function () { btn.disabled = false; btn.textContent = label; }, 3500);
      })
      .catch(function (err) {
        btn.textContent = err.message;
        window.setTimeout(function () { btn.disabled = false; btn.textContent = label; }, 4000);
      });
  }
  function downloadButton(cls) {
    return el("button", { class: cls || "btn", type: "button", "data-action": "download-kundli", text: "Download Kundli (PDF)", onclick: function (e) { downloadKundli(e.currentTarget); } });
  }

  function sendQuestion(text) {
    text = (text || "").trim();
    if (!text || state.chatBusy || !state.lastBody) return;
    var last = null;
    for (var i = state.chat.length - 1; i >= 0; i--) { if (state.chat[i].role === "bot" && state.chat[i].answer) { last = state.chat[i].answer.topic; break; } }
    state.chat.push({ role: "user", text: text });
    state.chatBusy = true;
    render();
    var body = Object.assign({}, state.lastBody, { question: text.slice(0, 400), depth: state.chatDepth, context_topic: last });
    api("/v1/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(function (a) {
      state.chat.push({ role: "bot", answer: a });
      track("question-asked", true);
    }).catch(function (err) {
      state.chat.push({ role: "bot", error: err.message + " No answer was generated." });
    }).then(function () {
      state.chatBusy = false; render();
      var log = document.getElementById("chat-log");
      if (log && log.lastElementChild) log.lastElementChild.scrollIntoView({ behavior: "smooth", block: "start" });
      var box = document.getElementById("chat-input"); if (box) box.focus({ preventScroll: true });
    });
  }

  function tabAsk() {
    var starters = ["Give me my full reading", "Tell me about my health", "How is my wealth and finances?", "Tell me about my career",
      "Tell me about love and relationships", "When is my marriage window and what kind of partner?", "Show my Dasha periods", "What does the next five years look like?"];
    var lastAnswer = null;
    state.chat.forEach(function (m) { if (m.role === "bot" && m.answer) lastAnswer = m.answer; });
    var chips = (lastAnswer && lastAnswer.suggested_followups ? lastAnswer.suggested_followups : starters);
    var input = el("input", { type: "text", id: "chat-input", maxlength: "400", autocomplete: "off", placeholder: "For example, when is a good period for marriage, or which planets are strong for me", "aria-label": "Your question" });
    var form = el("form", { class: "chat-form", onsubmit: function (e) { e.preventDefault(); sendQuestion(input.value); } },
      input, el("button", { class: "btn", type: "submit", disabled: state.chatBusy }, state.chatBusy ? "Working" : "Ask"));
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Ask My Astrologer" }),
        el("span", { class: "muted small", text: "Plain answers from your own chart." })),
      el("div", { class: "card" },
        el("div", { id: "chat-log", class: "chat-log", "aria-live": "polite" },
          state.chat.length ? state.chat.map(function (m) {
            if (m.role === "user") return el("div", { class: "msg user", text: m.text });
            if (m.error) return el("div", { class: "msg bot" }, el("div", { class: "notice error", text: m.error }));
            return answerNode(m.answer);
          }) : el("p", { class: "muted", text: "Ask anything about your chart, or pick a question below to begin." })),
        el("div", { class: "chips", style: "margin:1rem 0" }, chips.map(function (c) {
          return el("button", { class: "chip", type: "button", text: c, onclick: function () { sendQuestion(c); } });
        })),
        form),
      el("p", { class: "small muted", style: "margin-top:1rem", text: "Answers are written from your calculated chart using traditional rules, for learning and reflection. This beta has not been reviewed by practicing astrologers. It does not predict death, diagnose illness or give financial advice. Your questions are not saved." })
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
          el("h3", { text: "In your chart", style: "font-size:.95rem" }),
          el("ul", { class: "small" }, l.in_your_chart.map(function (t) { return el("li", { text: t }); })),
          el("h3", { text: "Exceptions", style: "font-size:.95rem" }), el("p", { class: "small", text: l.exception }),
          el("h3", { text: "A contrasting case", style: "font-size:.95rem" }), el("p", { class: "small", text: l.contrast })));
      });
    }
    if (!state.lessons && state.lastBody) {
      api("/v1/learn", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(state.lastBody) })
        .then(function (r) { state.lessons = r.lessons; draw(); })
        .catch(function (err) { holder.textContent = ""; holder.appendChild(el("div", { class: "notice error", text: err.message })); });
    }
    draw();
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Learn Jyotisha" }),
        el("span", { class: "muted small", text: "Each idea is shown through your own chart." })),
      holder,
      el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Ask a follow up question", onclick: function () { go("app", "ask"); } }))
    ];
  }

  function viewPrivacy() {
    function sec(h, ps) { return el("div", { class: "card" }, el("h3", { text: h }), ps.map(function (t) { return el("p", { class: "small", text: t }); })); }
    return el("div", { class: "narrow" },
      el("h2", { text: "Privacy and terms" }),
      sec("What you enter", ["You enter a date, a time and a place of birth. That is all this application asks for. It does not ask for your name, email or phone number, and there are no accounts."]),
      sec("Where it is kept", ["Your birth details are saved only in your own browser on your own device, so the chart opens again next time. You can remove them at any time under Settings, Delete my birth details.",
        "To calculate a chart or answer a question, your browser sends those details to this site's server. The server calculates the result, sends it back and keeps nothing. It has no database of users or charts.",
        "Questions you ask and the answers are not saved. They disappear when you close the page."]),
      sec("What is not done", [COUNTING
        ? "No advertising and no cookies. This site counts visits with GoatCounter, a privacy focused counter. It records which screen was opened, the site you came from, and your browser type, screen size and country. It never receives your birth details, your chart or your questions."
        : "No advertising, no tracking, no analytics and no cookies.", "No AI service or other outside company receives your details.", "The hosting provider may keep ordinary technical logs such as time and address of requests, as all web hosts do. Birth details are not written to this application's logs."]),
      sec("What this application is", ["My Janma Patrika is an educational tool. Astrology is a traditional system of interpretation and is not scientifically established. Nothing here is a prediction, a guarantee, or medical, financial, legal or other professional advice. Do not make important decisions on the basis of a reading.",
        "The calculations are tested against independent references. The readings come from a rule based engine and have not been reviewed by practicing astrologers.",
        "The software is open source under the GNU Affero General Public License version 3 and comes with no warranty."]),
      el("div", { class: "actions" }, el("button", { class: "btn quiet", type: "button", text: "Back", onclick: function () { state.record && state.confirmed ? go("app") : go("landing"); } })));
  }

  function viewApp() {
    var rec = state.record;
    if (!rec) return viewLanding();
    if (state.tab === "kundli") return tabKundli(rec);
    if (state.tab === "planets") return tabPlanets(rec);
    if (state.tab === "dasha") return tabDasha(rec);
    if (state.tab === "ask") return tabAsk();
    if (state.tab === "learn") return tabLearn();
    if (state.tab === "settings") return tabSettings(rec);
    return tabDashboard(rec);
  }

  function render() {
    renderNav();
    app.textContent = "";
    var view = state.view === "privacy" ? viewPrivacy()
      : state.view === "loading" ? el("div", { class: "narrow loading-card card", role: "status" },
          el("span", { class: "spinner dark", "aria-hidden": "true" }),
          el("div", null, el("h2", { text: "Opening your saved chart" }),
            el("p", { class: "muted", text: "Your chart is recalculated each time, so it is always fresh. This usually takes a few seconds." })))
      : state.view === "form" ? viewForm()
      : state.view === "confirm" ? viewConfirm()
      : state.view === "app" ? viewApp()
      : viewLanding();
    append(app, view);
  }

  /* ---------- start ---------- */

  document.getElementById("privacy-link").addEventListener("click", function () { go("privacy"); });
  document.getElementById("brand").addEventListener("click", function () {
    state.record && state.confirmed ? go("app", "dashboard") : go("landing");
  });

  function openSaved() {
    var saved = loadSaved();
    if (saved && saved.form && saved.form.place && saved.form.birth_date && saved.form.birth_time) {
      state.form = saved.form;
      if (saved.config) state.config = saved.config;
      state.view = "loading";
      // Results are never read from storage. The chart is recalculated by the engine every time.
      calculate().then(function () {
        state.confirmed = !!saved.confirmed;
        state.view = state.confirmed ? "app" : "confirm";
        render();
      }).catch(function (err) {
        state.record = null; state.view = "landing";
        state.startError = "Your saved chart could not be opened just now. " + err.message;
        render();
      });
    }
    render();
  }
  function start() { openSaved(); }

  // The landing page preview. Real engine output for an invented birth.
  api("/v1/sample").then(function (s) { state.sample = s; if (state.view === "landing") render(); })
    .catch(function () { /* the landing page works without the preview */ });

  // The 12 sign names for empty chart boxes come from the backend, not from this file.
  api("/v1/conventions").then(function (c) {
    if (c && c.rashis) { state.signNames = {}; c.rashis.forEach(function (r) { state.signNames[r.number] = r.name; }); render(); }
  }).catch(function () { /* boxes without planets stay unlabeled until the engine answers */ });

  start();
})();
