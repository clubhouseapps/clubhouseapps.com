/* DinnerPilot recipe library: browse filters, print list, servings scaler, multi-recipe printing.
   Pages are built by .site/recipes.py. fmtQty / unitLabel / ingredientLine mirror the Python functions of the
   same names there: change one, change the other. */
(function () {
  "use strict";
  var BASE = "/dinnerpilot/recipes/";
  var KEY = "dp-print-list";

  // ---------- print list (kept in this browser only) ----------
  function readList() {
    try { var v = JSON.parse(localStorage.getItem(KEY) || "[]"); return Array.isArray(v) ? v : []; }
    catch (e) { return []; }
  }
  function writeList(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* private mode: list lasts this page */ }
    syncPicks(list);
  }
  var memoryList = null;
  function getList() { return memoryList || (memoryList = readList()); }
  function toggle(slug) {
    var list = getList().slice();
    var i = list.indexOf(slug);
    if (i >= 0) list.splice(i, 1); else list.push(slug);
    memoryList = list;
    writeList(list);
  }
  function syncPicks(list) {
    list = list || getList();
    document.querySelectorAll("[data-pick]").forEach(function (b) {
      var on = list.indexOf(b.getAttribute("data-pick")) >= 0;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      if (b.classList.contains("rcp-pick")) b.textContent = on ? "✓ In print list" : "+ Print list";
      else b.textContent = on ? "In your print list ✓" : "Add to print list";
    });
    var tray = document.querySelector("[data-tray]");
    if (tray) {
      tray.hidden = list.length === 0;
      tray.querySelector("[data-tray-n]").textContent = list.length;
      tray.querySelector("[data-tray-word]").textContent = list.length === 1 ? "recipe" : "recipes";
      tray.querySelector("[data-tray-print]").href = BASE + "print/?r=" + encodeURIComponent(list.join(","));
    }
  }

  document.addEventListener("click", function (e) {
    var pick = e.target.closest("[data-pick]");
    if (pick) { e.preventDefault(); toggle(pick.getAttribute("data-pick")); return; }
    if (e.target.closest("[data-print]")) { window.print(); return; }
    if (e.target.closest("[data-tray-clear]")) { memoryList = []; writeList([]); }
  });

  // ---------- ingredient lines (mirror of recipes.py) ----------
  var FR = [[0, ""], [1 / 8, "⅛"], [1 / 4, "¼"], [1 / 3, "⅓"], [3 / 8, "⅜"], [1 / 2, "½"], [5 / 8, "⅝"],
    [2 / 3, "⅔"], [3 / 4, "¾"], [7 / 8, "⅞"], [1, ""]];
  function fmtQty(q) {
    if (q === null || q === undefined) return "";
    if (q >= 10) return String(Math.round(q));
    var whole = Math.floor(q), frac = q - whole, best = FR[0];
    FR.forEach(function (f) { if (Math.abs(f[0] - frac) < Math.abs(best[0] - frac)) best = f; });
    if (Math.abs(best[0] - frac) <= 0.04) {
      if (best[0] === 1) return String(whole + 1);
      if (best[1] === "") return whole ? String(whole) : "0";
      return (whole ? String(whole) : "") + best[1];
    }
    return q.toFixed(1).replace(/\.?0+$/, "");
  }
  var SING = {cups: "cup", tablespoons: "tablespoon", teaspoons: "teaspoon", cloves: "clove", slices: "slice",
    pounds: "pound", ounces: "ounce", lbs: "lb", pieces: "piece", stalks: "stalk", leaves: "leaf", sheets: "sheet",
    strips: "strip", cans: "can", heads: "head", sprigs: "sprig", pinches: "pinch", bunches: "bunch", jars: "jar",
    packages: "package", fillets: "fillet", links: "link", tortillas: "tortilla", bags: "bag", boxes: "box",
    sticks: "stick", dashes: "dash", handfuls: "handful", quarts: "quart", pints: "pint", loaves: "loaf",
    wedges: "wedge", ears: "ear", breasts: "breast", thighs: "thigh", patties: "patty", containers: "container"};
  var PLUR = {}; Object.keys(SING).forEach(function (k) { PLUR[SING[k]] = k; }); PLUR.lb = "lbs";
  var NO_UNIT = {"": 1, each: 1, whole: 1, count: 1, ea: 1};
  var WORDY = {"to taste": 1, "as needed": 1, "for serving": 1, "for garnish": 1, "optional": 1};
  function unitLabel(u, q) {
    if (NO_UNIT[u]) return "";
    if (/^\d/.test(u)) return "(" + u + ")";
    var m = /^([a-zA-Z]+)(\s*\(.*\))$/.exec(u), head = m ? m[1] : u, tail = m ? m[2] : "", low = head.toLowerCase();
    var many = q !== null && q !== undefined && q > 1;
    if (many && PLUR[low]) head = PLUR[low]; else if (!many && SING[low]) head = SING[low];
    if (tail && !many) tail = tail.replace(" each)", ")");
    return head + tail;
  }
  function splitUnit(raw) {
    raw = (raw || "").trim();
    if (raw.indexOf(",") >= 0 && raw.indexOf("(") < 0) {
      var i = raw.indexOf(","); return [raw.slice(0, i).trim(), raw.slice(i + 1).trim()];
    }
    return [raw, ""];
  }
  function ingredientLine(ing, scale) {
    var name = (ing.n || "").trim(), su = splitUnit(ing.u), unit = su[0], note = su[1];
    var q = ing.q === null || ing.q === undefined ? null : ing.q * scale;
    if (WORDY[unit.toLowerCase()] || q === null) {
      var tail = [NO_UNIT[unit.toLowerCase()] ? "" : unit, note].filter(Boolean).join(", ");
      return name + (tail ? ", " + tail : "");
    }
    var text = [fmtQty(q), unitLabel(unit, q), name].filter(Boolean).join(" ");
    return text + (note ? ", " + note : "");
  }

  // ---------- recipe page: servings scaler ----------
  function initServings(root) {
    var n = root.querySelector("[data-serves-n]");
    if (!n) return;
    var base = +n.getAttribute("data-base"), cur = base;
    root.querySelectorAll("[data-serves]").forEach(function (b) {
      b.addEventListener("click", function () {
        cur = Math.min(24, Math.max(1, cur + +b.getAttribute("data-serves")));
        n.textContent = cur;
        root.querySelectorAll("[data-ing]").forEach(function (s) {
          s.textContent = ingredientLine(JSON.parse(s.getAttribute("data-ing")), cur / base);
        });
      });
    });
  }
  document.querySelectorAll("article.rcp").forEach(initServings);

  // ---------- browse page ----------
  var grid = document.querySelector("[data-grid]");
  if (grid) initBrowse(grid);

  function initBrowse(grid) {
    var form = document.querySelector(".rcp-filters");
    var countEl = document.querySelector("[data-count]");
    var moreBtn = document.querySelector("[data-more]");
    var PAGE = 48, shown = PAGE, all = [], hits = [];
    var MEALS = {breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner"};
    var DIETS = {vegetarian: "Vegetarian", vegan: "Vegan", "gluten-free": "Gluten-free", "dairy-free": "Dairy-free",
      "nut-free": "Nut-free", keto: "Keto"};
    var DIFF = {easy: "Easy", moderate: "Moderate", complex: "Involved"};
    var TIER = ["", "$", "$$", "$$$"];
    var state = {q: "", meal: "", diet: "", cuisine: "", price: "", diff: "", sort: "", quick: false, kid: false, pot: false};

    // Filters live in the address, so a filtered list can be bookmarked or shared.
    var params = new URLSearchParams(location.search);
    Object.keys(state).forEach(function (k) {
      if (!params.has(k)) return;
      state[k] = typeof state[k] === "boolean" ? params.get(k) === "1" : params.get(k);
    });
    function writeUrl() {
      var p = new URLSearchParams();
      Object.keys(state).forEach(function (k) {
        var v = state[k];
        if (v === true) p.set(k, "1"); else if (v) p.set(k, v);
      });
      var s = p.toString();
      history.replaceState(null, "", location.pathname + (s ? "?" + s : ""));
    }
    function paintForm() {
      form.q.value = state.q;
      ["diet", "cuisine", "price", "diff", "sort"].forEach(function (k) { form[k].value = state[k]; });
      ["quick", "kid", "pot"].forEach(function (k) { form[k].checked = state[k]; });
      form.querySelectorAll("[data-meal]").forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-meal") === state.meal ? "true" : "false");
      });
    }

    var timer;
    form.addEventListener("input", function (e) {
      var t = e.target;
      if (!t.name) return;
      state[t.name] = t.type === "checkbox" ? t.checked : t.value;
      clearTimeout(timer);
      timer = setTimeout(apply, t.type === "search" ? 160 : 0);
    });
    form.addEventListener("click", function (e) {
      var m = e.target.closest("[data-meal]");
      if (m) { state.meal = m.getAttribute("data-meal"); paintForm(); apply(); }
      if (e.target.closest("[data-reset]")) {
        Object.keys(state).forEach(function (k) { state[k] = typeof state[k] === "boolean" ? false : ""; });
        paintForm(); apply();
      }
    });
    moreBtn.addEventListener("click", function () { shown += PAGE; render(); });

    function matches(r) {
      if (state.meal && r.meal !== state.meal) return false;
      if (state.diet && r.diets.indexOf(state.diet) < 0) return false;
      if (state.cuisine && r.cuisine.indexOf(state.cuisine) < 0) return false;
      if (state.price && String(r.tier) !== state.price) return false;
      if (state.diff && r.diff !== state.diff) return false;
      if (state.quick && !(r.time && r.time <= 30)) return false;
      if (state.kid && !r.kid) return false;
      if (state.pot && !r.pot) return false;
      if (state.q) {
        var words = state.q.toLowerCase().trim().split(/\s+/);
        var hay = r.titleLow + " " + r.cuisine + " " + r.ing;
        for (var i = 0; i < words.length; i++) if (hay.indexOf(words[i]) < 0) return false;
      }
      return true;
    }
    function apply() {
      hits = all.filter(matches);
      if (state.sort === "quick") hits.sort(function (a, b) { return (a.time || 999) - (b.time || 999); });
      shown = PAGE;
      writeUrl();
      render();
    }
    function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]; }); }
    function card(r) {
      var meta = [], chips = "";
      if (r.time) meta.push(r.time + ' min');
      if (r.diff) meta.push(DIFF[r.diff]);
      if (r.tier) meta.push(TIER[r.tier]);
      r.diets.slice(0, 3).forEach(function (d) { chips += ' <span class="rcp-chip rcp-chip--diet">' + DIETS[d] + '</span>'; });
      return '<li><div class="rcp-card">' +
        '<div class="rcp-card__top"><span>' + MEALS[r.meal] + (r.cuisineName ? ' · ' + esc(r.cuisineName) : '') + '</span>' +
        '<button type="button" class="rcp-pick" data-pick="' + r.slug + '" aria-pressed="false">+ Print list</button></div>' +
        '<div><h2><a href="' + BASE + r.slug + '/">' + esc(r.title) + '</a></h2><p>' + esc(r.desc) + '</p></div>' +
        '<div class="rcp-card__meta"><span>' + meta.join(" · ") + '</span>' + chips + '</div>' +
        '</div></li>';
    }
    function render() {
      countEl.textContent = hits.length.toLocaleString();
      grid.innerHTML = hits.length
        ? hits.slice(0, shown).map(card).join("")
        : '<li class="rcp-empty">No recipes match those filters. Try removing one, or <button type="button" class="link rcp-reset" data-reset-inline>reset them all</button>.</li>';
      var r = grid.querySelector("[data-reset-inline]");
      if (r) r.addEventListener("click", function () { form.querySelector("[data-reset]").click(); });
      moreBtn.hidden = shown >= hits.length;
      moreBtn.textContent = "Show more recipes (" + (hits.length - Math.min(shown, hits.length)).toLocaleString() + " more)";
      syncPicks();
    }

    paintForm();
    fetch(BASE + "recipes.json").then(function (res) { return res.json(); }).then(function (data) {
      var f = data.fields;
      all = data.rows.map(function (row) {
        var o = {}; f.forEach(function (k, i) { o[k] = row[i]; });
        o.titleLow = o.title.toLowerCase();
        return o;
      });
      apply();
    }).catch(function () {
      grid.innerHTML = '<li class="rcp-empty">The recipes didn&rsquo;t load. Refresh the page to try again.</li>';
    });
  }

  // ---------- print list page ----------
  var stack = document.querySelector("[data-stack]");
  if (stack) {
    var status = document.querySelector("[data-print-status]");
    var q = new URLSearchParams(location.search).get("r");
    var slugs = (q ? q.split(",") : getList()).map(function (s) { return s.trim(); })
      .filter(function (s) { return /^[a-z0-9-]+$/.test(s); });
    if (!slugs.length) {
      status.textContent = "Your print list is empty. Add recipes from the recipe list, then come back here.";
    } else {
      status.textContent = "Loading " + slugs.length + (slugs.length === 1 ? " recipe…" : " recipes…");
      Promise.all(slugs.map(function (s) {
        return fetch(BASE + s + "/").then(function (r) { return r.ok ? r.text() : null; }).catch(function () { return null; });
      })).then(function (pages) {
        var ok = 0;
        pages.forEach(function (html) {
          if (!html) return;
          var doc = new DOMParser().parseFromString(html, "text/html");
          var art = doc.querySelector("article.rcp");
          if (!art) return;
          stack.appendChild(document.importNode(art, true));
          ok++;
        });
        stack.querySelectorAll("article.rcp").forEach(initServings);
        status.textContent = ok === 1 ? "1 recipe, ready to print."
          : ok + " recipes, ready to print. Each one starts on a new page.";
        if (ok < slugs.length) status.textContent += " " + (slugs.length - ok) + " could not be found.";
      });
    }
  }

  syncPicks();
})();
