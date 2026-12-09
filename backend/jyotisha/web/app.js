/* Jyotisha web interface.
 *
 * Rule. This file computes nothing astrological. Every sign, Nakshatra, Pada,
 * house and degree shown on screen is read from the backend calculation record.
 * The only fixed table here is the layout of the South Indian chart, which is
 * a drawing convention (which sign sits in which box), not a calculation.
 */
(function () {
  "use strict";

  var STORE_KEY = "jyotisha.profile.v1";
  var FEEDBACK_URL = "https://github.com/supriyarajeev/jyotisha/issues/new";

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
    signNames: null,
    confirmed: false,
    selected: "Moon"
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

  function api(path, options) {
    return fetch(path, options).then(function (res) {
      return res.json().catch(function () { return null; }).then(function (body) {
        if (!res.ok) {
          var detail = body && body.detail;
          var err = new Error(
            (detail && detail.message) ||
            (Array.isArray(detail) && detail[0] && detail[0].msg) ||
            "The calculation service returned an error (" + res.status + ")."
          );
          err.status = res.status;
          err.detail = detail;
          throw err;
        }
        return body;
      });
    }, function () {
      throw new Error("Could not reach the calculation service. Check that it is running, then try again.");
    });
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

  function go(view, tab) {
    state.view = view;
    if (tab) state.tab = tab;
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
    return api("/v1/birth-identity", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
    }).then(function (rec) {
      state.record = rec;
      return rec;
    });
  }

  /* ---------- navigation ---------- */

  var TABS = [["dashboard", "Dashboard"], ["kundli", "My Kundli"], ["planets", "Planetary Positions"], ["settings", "Settings"]];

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

  function viewLanding() {
    var saved = !!state.record;
    return [
      el("section", { class: "hero" },
        el("div", { class: "eyebrow", text: "South Indian Vedic Astrology" }),
        el("h1", { text: "Understand your chart. Explore your journey." }),
        el("p", { class: "lead", text: "Discover your Vedic birth chart, planetary influences and the traditional timing of important life periods." }),
        el("div", { class: "actions" },
          el("button", { class: "btn", type: "button", text: saved ? "Open my birth chart" : "Create my birth chart",
            onclick: function () { saved ? go("app", "dashboard") : go("form"); } }),
          el("button", { class: "btn secondary", type: "button", text: "Explore Jyotisha",
            onclick: function () { document.getElementById("explore").scrollIntoView({ behavior: "smooth" }); } })
        )
      ),
      el("section", { class: "grid two", id: "explore" },
        el("div", { class: "card" },
          el("h2", { text: "How this chart is calculated" }),
          el("ul", { class: "convention-list" },
            convRow("Tradition", "South Indian Parashari"),
            convRow("Zodiac", "Sidereal"),
            convRow("Ayanamsha", "Lahiri"),
            convRow("Lunar mansions", "27 Nakshatras"),
            convRow("Primary timing system", "Vimshottari Dasha")
          ),
          el("p", { class: "muted small", text: "Dasha timelines are part of the plan and are not available in this beta yet." })
        ),
        el("div", { class: "card" },
          el("h2", { text: "What you will see" }),
          el("p", { text: "Enter a date, a place and a time of birth. The engine works out where the Sun, the Moon and the planets stood at that moment, and draws them in the traditional South Indian square chart." }),
          el("p", { text: "You will see your Janma Rashi (Moon sign), your Janma Nakshatra (birth star) with its Pada, and your Lagna (rising sign), each with plain explanations." }),
          el("div", { class: "notice" },
            el("h3", { text: "An educational tool" }),
            el("span", { text: "Astrology is a traditional system of interpretation. It is not scientifically established prediction. This beta shows calculated positions and explains terms. It makes no predictions." })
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

    var dateInput = el("input", { type: "date", id: "bdate", required: true, value: f.birth_date, min: "1200-01-01", max: "2399-12-31",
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
      if (!f.place) { showError("Please choose the place of birth from the list."); return; }
      if (!f.birth_time) { showError("Please enter the time of birth."); timeInput.focus(); return; }
      submit.disabled = true;
      submit.textContent = "";
      append(submit, [el("span", { class: "spinner", "aria-hidden": "true" }), "Calculating"]);
      calculate().then(function () {
        state.confirmed = false;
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
      el("p", { class: "muted", text: "Three details are all the engine needs. You can correct them at any time." }),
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

  function kundli(rec, onSelect) {
    var byRashi = {};
    points(rec).forEach(function (p) { (byRashi[p.rashi_number] = byRashi[p.rashi_number] || []).push(p); });
    var names = state.signNames || signNamesFrom(rec);
    var grid = el("div", { class: "kundli", role: "group", "aria-label": "South Indian birth chart. Signs are fixed in place. Select a planet for details." });
    Object.keys(SIGN_CELLS).forEach(function (num) {
      var pos = SIGN_CELLS[num], n = +num;
      var isLagna = rec.lagna.rashi_number === n;
      var cell = el("div", { class: "sign" + (isLagna ? " lagna" : ""), style: "grid-row:" + pos[0] + ";grid-column:" + pos[1], "data-rashi": String(n) },
        el("div", { class: "sname", text: names[n] || "" }),
        el("div", { class: "bodies" }, (byRashi[n] || []).map(function (p) {
          var showRetro = p.retrograde === true && p.name !== "Rahu" && p.name !== "Ketu";
          return el("button", { class: "body-chip" + (p.name === "Lagna" ? " asc" : ""), type: "button", "data-point": p.name,
            "aria-pressed": state.selected === p.name ? "true" : "false",
            "aria-label": p.name + " in " + p.rashi + (showRetro ? ", retrograde" : ""),
            onclick: function () { onSelect(p.name); } },
            ABBR[p.name] || p.name, showRetro ? el("sup", { text: "R" }) : null);
        }))
      );
      grid.appendChild(cell);
    });
    grid.appendChild(el("div", { class: "center" },
      el("div", { class: "t", text: "Rashi" }),
      el("div", { class: "d", text: niceDate(rec.input.birth_date) }),
      el("div", { class: "d", text: rec.input.place_name || "" })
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
    var cols = ["Planet", "Sign", "Degree", "Nakshatra", "Pada", "Nakshatra lord", "House", "Motion"];
    return el("table", { class: "planets" },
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
          el("td", { "data-label": "Motion" }, motion)
        );
      }))
    );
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
      ["Navamsa and other divisional charts", false], ["Vimshottari Dasha explorer", false],
      ["Ask My Astrologer", false], ["Learn Jyotisha", false]
    ];
    return el("ul", { class: "status-list" }, items.map(function (i) {
      return el("li", null, el("span", { text: i[0] }), el("span", { class: "pill " + (i[1] ? "ready" : "later"), text: i[1] ? "Available" : "Not built yet" }));
    }));
  }

  function tabDashboard(rec) {
    return [
      el("div", { class: "section-title" }, el("h2", { text: "Welcome" }),
        el("span", { class: "muted small", text: niceDate(rec.input.birth_date) + " · " + (rec.input.place_name || "") })),
      el("div", { class: "card" }, identityTiles(rec)),
      el("div", { class: "grid two", style: "margin-top:1.25rem" },
        el("div", { class: "card" },
          el("h3", { text: "Your Kundli" }),
          el("div", { class: "kundli-wrap" }, kundli(rec, function (n) { state.selected = n; go("app", "kundli"); })),
          el("div", { class: "actions" },
            el("button", { class: "btn quiet", type: "button", text: "Open My Kundli", onclick: function () { go("app", "kundli"); } }),
            el("button", { class: "btn quiet", type: "button", text: "Planetary positions", onclick: function () { go("app", "planets"); } }))
        ),
        el("div", null,
          el("div", { class: "card" }, el("h3", { text: "Birth details" }), birthSummary(rec)),
          el("div", { class: "card" }, el("h3", { text: "What is available in this beta" }), featureStatus())
        )
      ),
      warningsBox(rec) ? el("div", { style: "margin-top:1.25rem" }, warningsBox(rec)) : null
    ];
  }

  function tabKundli(rec) {
    var detail = el("div", { class: "card", "aria-live": "polite" });
    var wrap = el("div", { class: "kundli-wrap" });
    function draw() {
      wrap.textContent = ""; detail.textContent = "";
      wrap.appendChild(kundli(rec, function (n) { state.selected = n; draw(); }));
      detail.appendChild(pointDetail(rec, state.selected));
    }
    draw();
    return [
      el("div", { class: "section-title" }, el("h2", { text: "My Kundli" }), el("span", { class: "muted small", text: "South Indian style. Signs stay fixed and the planets move." })),
      el("div", { class: "grid two" },
        el("div", { class: "card" }, wrap,
          el("div", { class: "legend" }, Object.keys(ABBR).map(function (k) {
            return el("span", null, el("b", { text: ABBR[k] }), " " + (k === "Lagna" ? "Lagna" : k));
          })),
          el("p", { class: "small muted", style: "text-align:center;margin:.75rem 0 0", text: "The shaded box with the gold corner is the Lagna. A small R marks a retrograde planet." })
        ),
        el("div", null, detail,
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
      el("p", { class: "small muted", style: "margin-top:1rem", text: "Dignity, combustion and aspects are not shown because they have not been validated yet." })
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
                state.record = null; state.confirmed = false; state.selected = "Moon";
                state.form = { birth_date: "", birth_time: "", place: null, fold: null };
                go("landing");
              } }))
          ),
          el("div", { class: "card" },
            el("h3", { text: "Privacy" }),
            el("p", { class: "small", text: "Your birth details are kept only in this browser on this device, so that the chart opens again next time. They are sent to the calculation engine to compute the chart and are not stored there. Nothing is sent to any AI service. Deleting removes them from this browser." })
          ),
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

  function viewApp() {
    var rec = state.record;
    if (!rec) return viewLanding();
    if (state.tab === "kundli") return tabKundli(rec);
    if (state.tab === "planets") return tabPlanets(rec);
    if (state.tab === "settings") return tabSettings(rec);
    return tabDashboard(rec);
  }

  function render() {
    renderNav();
    app.textContent = "";
    var view = state.view === "form" ? viewForm()
      : state.view === "confirm" ? viewConfirm()
      : state.view === "app" ? viewApp()
      : viewLanding();
    append(app, view);
  }

  /* ---------- start ---------- */

  document.getElementById("brand").addEventListener("click", function () {
    state.record && state.confirmed ? go("app", "dashboard") : go("landing");
  });

  function start() {
    var saved = loadSaved();
    if (saved && saved.form && saved.form.place && saved.form.birth_date && saved.form.birth_time) {
      state.form = saved.form;
      if (saved.config) state.config = saved.config;
      // Results are never read from storage. The chart is recalculated by the engine every time.
      calculate().then(function () {
        state.confirmed = !!saved.confirmed;
        state.view = state.confirmed ? "app" : "confirm";
        render();
      }).catch(function () { state.record = null; render(); });
    }
    render();
  }

  // The 12 sign names for empty chart boxes come from the backend, not from this file.
  api("/v1/conventions").then(function (c) {
    if (c && c.rashis) { state.signNames = {}; c.rashis.forEach(function (r) { state.signNames[r.number] = r.name; }); render(); }
  }).catch(function () { /* boxes without planets stay unlabeled until the engine answers */ });

  start();
})();
