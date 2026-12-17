#!/usr/bin/env python3
"""Build the DinnerPilot recipe library: /dinnerpilot/recipes/.

Makes, from .site/data/recipes_export.json (an export of the app's recipe catalog in Supabase):

    dinnerpilot/recipes/index.html          the browse page (search + the app's filters + print list)
    dinnerpilot/recipes/recipes.json        the browse page's data (one short row per recipe)
    dinnerpilot/recipes/<slug>/index.html   one printable page per recipe, with Recipe schema
    dinnerpilot/recipes/print/index.html    prints several recipes at once (?r=slug,slug,...)
    sitemap.xml                             the recipe URLs, replacing any listed before

recipes.css and recipes.js in dinnerpilot/recipes/ are hand-written; this script never touches them.

Run from the Website folder after a new export, or after changing the shared blocks in stamp.py:

    python3 .site/recipes.py

The filters match the app's recipe browser (RecipeBrowserView.swift): meal, diet, cuisine, price,
difficulty, 30 minutes or less, kid-friendly, one pot, and a search over title, cuisine and ingredients.
Diet tags follow SupabaseRecipe in the app: the verified_* flags, vegan counts as vegetarian, and a
"verified gluten-free" recipe with an unlabeled gluten-risk ingredient (miso, soy sauce...) is not shown
as gluten-free. Price is shown as $ / $$ / $$$ (the catalog split in thirds by estimated cost), never as
a dollar figure, so the site can't drift from the app's own estimates.
"""
import html
import json
import math
import pathlib
import re
import shutil
import unicodedata
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".site"))
import stamp  # noqa: E402  (shared head, header, footer and scripts)

SRC = ROOT / ".site/data/recipes_export.json"
OUT = ROOT / "dinnerpilot/recipes"
SITE = "https://clubhouseapps.com"
BASE = "/dinnerpilot/recipes/"
APP_STORE = "https://apps.apple.com/us/app/dinnerpilot/id6792765639"
UPDATED = "December 16, 2026"
UPDATED_ISO = "2026-12-16"

# The app's cuisine filter chips (RecipeBrowserView.cuisines); a recipe matches when its cuisine contains
# the chip's name, so "italian-american" shows under Italian and American, as in the app.
CUISINES = ["American", "Italian", "Mexican", "Chinese", "Japanese", "Thai", "Indian", "Mediterranean",
            "French", "Greek", "Spanish", "Korean", "Middle Eastern"]
DIETS = [("vegetarian", "Vegetarian"), ("vegan", "Vegan"), ("gluten-free", "Gluten-free"),
         ("dairy-free", "Dairy-free"), ("nut-free", "Nut-free"), ("keto", "Keto")]
DIET_NAME = dict(DIETS)
MEALS = {"breakfast": "Breakfast", "lunch": "Lunch", "dinner": "Dinner"}
DIFFICULTY = {"easy": "Easy", "moderate": "Moderate", "complex": "Involved"}
TIERS = {1: "$", 2: "$$", 3: "$$$"}
TIER_NAME = {1: "Budget", 2: "Mid-range", 3: "Premium"}

GLUTEN_CHECK = ["miso", "taco seasoning", "fajita seasoning", "enchilada sauce", "soy sauce", "teriyaki",
                "hoisin", "malt", "barley", "seitan", "panko", "breadcrumb", "bread crumb", "couscous",
                "bulgur"]


def gluten_risk(names):
    for n in names:
        n = n.lower()
        if "gluten-free" in n or "gluten free" in n:
            continue
        if any(t in n for t in GLUTEN_CHECK):
            return True
    return False


# ---------------------------------------------------------------------------------------------------
# Ingredient lines. recipes.js has the same rules (fmtQty / unitLabel / line) for the servings scaler:
# change one, change the other.

FRACTIONS = [(0, ""), (1 / 8, "⅛"), (1 / 4, "¼"), (1 / 3, "⅓"), (3 / 8, "⅜"), (1 / 2, "½"), (5 / 8, "⅝"),
             (2 / 3, "⅔"), (3 / 4, "¾"), (7 / 8, "⅞"), (1, "")]


def fmt_qty(q):
    if q is None:
        return ""
    if q >= 10:
        return str(round(q))
    whole = math.floor(q)
    frac = q - whole
    best = min(FRACTIONS, key=lambda f: abs(f[0] - frac))
    if abs(best[0] - frac) <= 0.04:
        if best[0] == 1:
            return str(whole + 1)
        if best[1] == "":
            return str(whole) if whole else "0"
        return (str(whole) if whole else "") + best[1]
    s = f"{q:.1f}".rstrip("0").rstrip(".")
    return s


SINGULAR = {"cups": "cup", "tablespoons": "tablespoon", "teaspoons": "teaspoon", "cloves": "clove",
            "slices": "slice", "pounds": "pound", "ounces": "ounce", "lbs": "lb", "pieces": "piece",
            "stalks": "stalk", "leaves": "leaf", "sheets": "sheet", "strips": "strip", "cans": "can",
            "heads": "head", "sprigs": "sprig", "pinches": "pinch", "bunches": "bunch", "jars": "jar",
            "packages": "package", "fillets": "fillet", "links": "link", "tortillas": "tortilla",
            "bags": "bag", "boxes": "box", "sticks": "stick", "dashes": "dash", "handfuls": "handful",
            "quarts": "quart", "pints": "pint", "loaves": "loaf", "wedges": "wedge", "ears": "ear",
            "breasts": "breast", "thighs": "thigh", "patties": "patty", "containers": "container"}
PLURAL = {v: k for k, v in SINGULAR.items()}
PLURAL["lb"] = "lbs"
NO_UNIT = {"", "each", "whole", "count", "ea"}
WORDY = {"to taste", "as needed", "for serving", "for garnish", "optional"}


def unit_label(u, q):
    """'cups' -> 'cup' for 1 or less; 'can (15 oz)' -> 'cans (15 oz)' for more than 1."""
    if u in NO_UNIT:
        return ""
    if u[:1].isdigit():                      # "6 oz each" -> "(6 oz each)": 4 (6 oz each) salmon fillets
        return f"({u})"
    m = re.match(r"^([a-zA-Z]+)(\s*\(.*\))$", u)
    head, tail = (m.group(1), m.group(2)) if m else (u, "")
    low = head.lower()
    many = q is not None and q > 1
    if many and low in PLURAL:
        head = PLURAL[low]
    elif not many and low in SINGULAR:
        head = SINGULAR[low]
    if tail and not many:
        tail = tail.replace(" each)", ")")
    return head + tail


def split_unit(raw):
    """'lbs, cut into pieces' -> ('lbs', 'cut into pieces')."""
    raw = (raw or "").strip()
    if "," in raw and "(" not in raw:
        u, note = raw.split(",", 1)
        return u.strip(), note.strip()
    return raw, ""


def ingredient_line(ing, scale=1.0):
    name = (ing.get("name") or "").strip()
    unit, note = split_unit(ing.get("unit"))
    q = ing.get("quantity")
    if q is not None:
        q = q * scale
    if unit.lower() in WORDY or q is None:
        tail = ", ".join(x for x in [unit if unit.lower() not in NO_UNIT else "", note] if x)
        return name + (f", {tail}" if tail else "")
    label = unit_label(unit, q)
    text = " ".join(x for x in [fmt_qty(q), label, name] if x)
    return text + (f", {note}" if note else "")


# ---------------------------------------------------------------------------------------------------

def slugify(title):
    t = unicodedata.normalize("NFKD", title.lower().replace("œ", "oe").replace("æ", "ae"))
    t = "".join(c for c in t if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", "-", t.replace("&", " and ").replace("'", "")).strip("-")
    return s[:70].rstrip("-")


def nice_cuisine(c):
    """'italian-american' -> 'Italian-American', 'middle eastern' -> 'Middle Eastern'."""
    c = (c or "").strip().lower()
    return re.sub(r"[a-z]+", lambda m: m.group(0).capitalize(), c)


def iso_minutes(m):
    return f"PT{int(m)}M" if m else None


def esc(s):
    return html.escape(str(s or ""), quote=True)


def load():
    rows = json.loads(SRC.read_text())
    seen, out, slugs = set(), [], set()
    for r in rows:
        key = r["title"].strip().lower()
        if key in seen:          # the app shows one recipe per title (dedupedByTitle)
            continue
        seen.add(key)
        names = [i.get("name", "") for i in r["ingredients"]]
        diets = []
        if r.get("vg") or r.get("v"):
            diets.append("vegetarian")
        if r.get("v"):
            diets.append("vegan")
        if r.get("gf") and not gluten_risk(names):
            diets.append("gluten-free")
        if r.get("df"):
            diets.append("dairy-free")
        if r.get("nf"):
            diets.append("nut-free")
        if r.get("k"):
            diets.append("keto")
        slug = base = slugify(r["title"])
        n = 2
        while slug in slugs:
            slug = f"{base}-{n}"
            n += 1
        slugs.add(slug)
        tt = r.get("tt") or ((r.get("pt") or 0) + (r.get("ct") or 0)) or None
        out.append({**r, "slug": slug, "diets": diets, "tt": tt,
                    "cuisine_nice": nice_cuisine(r.get("cuisine"))})
    costs = sorted(float(r["cost"]) for r in out if r.get("cost") is not None)
    lo = costs[(len(costs) - 1) // 3]
    hi = costs[len(costs) - 1 - (len(costs) - 1) // 3]
    for r in out:
        c = float(r["cost"]) if r.get("cost") is not None else None
        r["tier"] = None if c is None else (1 if c <= lo else 3 if c >= hi else 2)
    out.sort(key=lambda r: r["title"].lower())
    return out


# ---------------------------------------------------------------------------------------------------
# Page shell: the site's shared blocks, stamped the same way stamp.py does it.

def shell(depth, title, description, canonical, body, extra_head="", ld=None, robots=None):
    p = "../" * depth
    ld_tag = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n' if ld else ""
    robots_tag = f'<meta name="robots" content="{robots}">\n' if robots else ""
    return f"""<!doctype html>
<html lang="en" data-type="software" data-radius="soft" data-ground="sky" data-buttons="tonal" data-motion>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{robots_tag}<link rel="canonical" href="{SITE}{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{SITE}{canonical}">
<meta property="og:image" content="{SITE}/share.jpg">
{ld_tag}<!-- site:head -->
{stamp.head(p)}
<!-- /site:head -->
<link rel="stylesheet" href="{p}dinnerpilot/recipes/recipes.css?v={stamp.ver('dinnerpilot/recipes/recipes.css')}">
{extra_head}</head>
<body>
<!-- site:header current=apps -->
{stamp.header(p, current="apps")}
<!-- /site:header -->

{body}

<footer class="footer">
  <div class="wrap">
      <!-- site:footer-links -->
{stamp.footer_links(p)}
<!-- /site:footer-links -->
  </div>
</footer>

<!-- site:scripts -->
{stamp.scripts(p)}
<!-- /site:scripts -->
<script src="{p}dinnerpilot/recipes/recipes.js?v={stamp.ver('dinnerpilot/recipes/recipes.js')}" defer></script>
</body>
</html>
"""


CTA = f"""<aside class="rcp-cta no-print">
  <p class="t-label">DinnerPilot</p>
  <h2>Plan a whole week of dinners like this</h2>
  <p>DinnerPilot plans meals for everyone in your house to fit the weekly grocery budget you set, then builds
  one grocery list with an estimated total. Free on the App Store for iPhone.</p>
  <a class="btn btn--primary" href="{APP_STORE}">Get DinnerPilot on the App Store</a>
</aside>"""

DIET_NOTE = ("Diet labels are a guide, not a guarantee. If someone has a food allergy, check every "
             "ingredient's package label.")


def recipe_page(r, related):
    meal = MEALS.get(r["meal_type"], r["meal_type"].title())
    servings = r.get("servings") or 4
    facts = []
    if r.get("pt"):
        facts.append(("Prep", f"{r['pt']} min"))
    if r.get("ct"):
        facts.append(("Cook", f"{r['ct']} min"))
    if r.get("tt"):
        facts.append(("Total", f"{r['tt']} min"))
    facts_html = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts)
    facts_html += (f'<div class="rcp-serves"><dt>Serves</dt><dd>'
                   f'<button type="button" class="rcp-step no-print" data-serves="-1" aria-label="Fewer servings">−</button>'
                   f'<span data-serves-n data-base="{servings}">{servings}</span>'
                   f'<button type="button" class="rcp-step no-print" data-serves="1" aria-label="More servings">+</button>'
                   f'</dd></div>')
    if r.get("difficulty"):
        facts_html += f"<div><dt>Effort</dt><dd>{DIFFICULTY.get(r['difficulty'], r['difficulty'].title())}</dd></div>"
    if r.get("tier"):
        facts_html += (f'<div><dt>Cost</dt><dd title="{TIER_NAME[r["tier"]]} next to other DinnerPilot recipes">'
                       f'{TIERS[r["tier"]]}</dd></div>')

    tags = [meal]
    if r["cuisine_nice"]:
        tags.append(r["cuisine_nice"])
    tags += [DIET_NAME[d] for d in r["diets"]]
    if r.get("kf"):
        tags.append("Kid-friendly")
    if r.get("op"):
        tags.append("One pot")
    tags_html = "".join(f"<li>{esc(t)}</li>" for t in tags)

    ings = []
    for i, ing in enumerate(r["ingredients"]):
        data = esc(json.dumps({"n": ing.get("name"), "u": ing.get("unit"), "q": ing.get("quantity")},
                              ensure_ascii=False))
        ings.append(f'<li><label><input type="checkbox" class="no-print"><span data-ing="{data}">'
                    f'{esc(ingredient_line(ing))}</span></label></li>')
    steps = "".join(f"<li>{esc(s)}</li>" for s in r["steps"])

    rel_html = ""
    if related:
        rel_html = ('<nav class="rcp-related no-print" aria-label="More recipes"><h2>More recipes like this</h2><ul>'
                    + "".join(f'<li><a href="{BASE}{x["slug"]}/">{esc(x["title"])}</a>'
                              f'<span>{esc(MEALS.get(x["meal_type"], ""))}'
                              f'{" · " + str(x["tt"]) + " min" if x.get("tt") else ""}</span></li>'
                              for x in related)
                    + "</ul></nav>")

    desc = (r.get("description") or "").strip()
    body = f"""<main id="top" class="doc rcp-doc">
  <div class="wrap">
    <article class="rcp" data-slug="{r['slug']}">
      <p class="rcp-brand print-only">DinnerPilot recipes · clubhouseapps.com/dinnerpilot/recipes/{r['slug']}/</p>
      <header class="rcp-head">
        <a class="t-label rcp-crumb no-print" href="{BASE}">DinnerPilot recipes</a>
        <h1>{esc(r['title'])}</h1>
        <p class="rcp-desc">{esc(desc)}</p>
        <ul class="rcp-tags">{tags_html}</ul>
        <dl class="rcp-facts">{facts_html}</dl>
        <div class="rcp-actions no-print">
          <button type="button" class="btn btn--primary" data-print>Print or save as PDF</button>
          <button type="button" class="btn btn--secondary" data-pick="{r['slug']}">Add to print list</button>
        </div>
      </header>
      <div class="rcp-body">
        <section class="rcp-ings">
          <h2>Ingredients</h2>
          <ul>{''.join(ings)}</ul>
        </section>
        <section class="rcp-steps">
          <h2>Steps</h2>
          <ol>{steps}</ol>
        </section>
      </div>
      <p class="rcp-note">{DIET_NOTE if r['diets'] else ''}</p>
    </article>
    {CTA}
    {rel_html}
  </div>
</main>"""

    ld = {
        "@context": "https://schema.org", "@type": "Recipe", "name": r["title"], "description": desc,
        "author": {"@type": "Organization", "name": "DinnerPilot", "url": f"{SITE}/dinnerpilot/"},
        "datePublished": UPDATED_ISO, "recipeCategory": meal, "recipeYield": f"{servings} servings",
        "recipeIngredient": [ingredient_line(i) for i in r["ingredients"]],
        "recipeInstructions": [{"@type": "HowToStep", "text": s} for s in r["steps"]],
        "keywords": ", ".join(tags),
    }
    if r["cuisine_nice"]:
        ld["recipeCuisine"] = r["cuisine_nice"]
    for k, f in (("prepTime", "pt"), ("cookTime", "ct"), ("totalTime", "tt")):
        if r.get(f):
            ld[k] = iso_minutes(r[f])
    sd = [s for d, s in (("vegan", "VeganDiet"), ("vegetarian", "VegetarianDiet"), ("gluten-free", "GlutenFreeDiet"))
          if d in r["diets"]]
    if sd:
        ld["suitableForDiet"] = [f"https://schema.org/{s}" for s in sd]

    title = f"{r['title']}: {meal.lower()} recipe, serves {servings} | DinnerPilot"
    meta = desc if len(desc) > 40 else f"{r['title']}: ingredients and step-by-step directions. Free to print."
    return shell(3, title, meta[:300], f"{BASE}{r['slug']}/", body, ld=ld)


def related_for(r, by_group):
    pool = by_group.get((r["meal_type"], r.get("cuisine")), [])
    if len(pool) < 5:
        pool = pool + [x for x in by_group.get((r["meal_type"], None), []) if x not in pool]
    idx = pool.index(r) if r in pool else 0
    picks = [pool[(idx + k) % len(pool)] for k in range(1, len(pool))]
    return [x for x in picks if x is not r][:4]


def index_page(recipes):
    count = f"{len(recipes):,}"
    opts = lambda pairs: "".join(f'<option value="{v}">{esc(t)}</option>' for v, t in pairs)
    body = f"""<main id="top" class="doc rcp-doc">
  <div class="wrap">
    <header class="rcp-ix-head">
      <a class="t-label" href="/dinnerpilot/">DinnerPilot</a>
      <h1>{count} family recipes, free to print</h1>
      <p class="rcp-lead">Every recipe in the DinnerPilot app. Filter by meal, diet, cuisine and time, then print
      one recipe or a stack of them, or save them as a PDF.</p>
    </header>

    <form class="rcp-filters" role="search" aria-label="Filter recipes" onsubmit="return false">
      <div class="field rcp-search"><label for="f-q">Search</label>
        <input id="f-q" name="q" type="search" placeholder="Title, cuisine or ingredient" autocomplete="off"></div>
      <div class="rcp-seg" role="group" aria-label="Meal">
        <button type="button" data-meal="" aria-pressed="true">All</button>
        <button type="button" data-meal="breakfast" aria-pressed="false">Breakfast</button>
        <button type="button" data-meal="lunch" aria-pressed="false">Lunch</button>
        <button type="button" data-meal="dinner" aria-pressed="false">Dinner</button>
      </div>
      <div class="rcp-selects">
        <div class="field"><label for="f-diet">Diet</label><select id="f-diet" name="diet">
          <option value="">Any diet</option>{opts(DIETS)}</select></div>
        <div class="field"><label for="f-cuisine">Cuisine</label><select id="f-cuisine" name="cuisine">
          <option value="">Any cuisine</option>{opts((c.lower(), c) for c in CUISINES)}</select></div>
        <div class="field"><label for="f-price">Price</label><select id="f-price" name="price">
          <option value="">Any price</option>{opts((str(k), f"{TIERS[k]} {TIER_NAME[k]}") for k in TIERS)}</select></div>
        <div class="field"><label for="f-diff">Effort</label><select id="f-diff" name="diff">
          <option value="">Any effort</option>{opts(DIFFICULTY.items())}</select></div>
        <div class="field"><label for="f-sort">Sort</label><select id="f-sort" name="sort">
          <option value="">A to Z</option><option value="quick">Quickest first</option></select></div>
      </div>
      <div class="rcp-toggles">
        <label><input type="checkbox" name="quick"> 30 minutes or less</label>
        <label><input type="checkbox" name="kid"> Kid-friendly</label>
        <label><input type="checkbox" name="pot"> One pot</label>
        <button type="button" class="link rcp-reset" data-reset>Reset filters</button>
      </div>
    </form>

    <p class="rcp-count" aria-live="polite"><span data-count>{count}</span> recipes</p>
    <ul class="rcp-grid" data-grid></ul>
    <div class="rcp-more"><button type="button" class="btn btn--secondary" data-more hidden>Show more recipes</button></div>
    <noscript><p>Turn on JavaScript to search and filter. Every recipe is also listed in the
      <a href="/sitemap.xml">site map</a>.</p></noscript>

    <div class="rcp-ix-notes">
      <p>{DIET_NOTE}</p>
      <p>How these recipes were made: DinnerPilot's recipe library was drafted with AI assistance and checked for
      ingredients, steps and diet labels. Cost is shown from $ to $$$ next to the other recipes here; the app gives
      an estimated grocery total for your week.</p>
    </div>
    {CTA}
  </div>
</main>

<div class="rcp-tray" data-tray hidden>
  <div class="wrap rcp-tray__bar">
    <p><strong data-tray-n>0</strong> <span data-tray-word>recipes</span> in your print list</p>
    <div>
      <button type="button" class="btn btn--secondary btn--sm" data-tray-clear>Clear</button>
      <a class="btn btn--primary btn--sm" data-tray-print href="{BASE}print/">Print or save as PDF</a>
    </div>
  </div>
</div>"""
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "DinnerPilot recipes",
          "description": f"{count} family recipes from the DinnerPilot app, free to print.",
          "url": f"{SITE}{BASE}", "publisher": {"@type": "Organization", "name": "Clubhouse Apps LLC"}}
    return shell(2, f"{count} Free Family Recipes to Print: Breakfast, Lunch & Dinner | DinnerPilot",
                 f"Search and filter {count} family recipes by meal, diet, cuisine, price and time. Print one or "
                 "several, or save them as a PDF. Free from DinnerPilot.",
                 BASE, body, ld=ld)


def print_page():
    body = f"""<main id="top" class="doc rcp-doc">
  <div class="wrap">
    <header class="rcp-ix-head no-print">
      <a class="t-label" href="{BASE}">DinnerPilot recipes</a>
      <h1>Your print list</h1>
      <p class="rcp-lead" data-print-status>Loading your recipes…</p>
      <div class="rcp-actions">
        <button type="button" class="btn btn--primary" data-print>Print or save as PDF</button>
        <a class="btn btn--secondary" href="{BASE}">Add more recipes</a>
      </div>
      <p class="t-small muted">Each recipe starts on a new page. To save a PDF, choose “Save as PDF” as the printer.</p>
    </header>
    <div class="rcp-stack" data-stack></div>
  </div>
</main>"""
    return shell(3, "Print list | DinnerPilot recipes", "Print several DinnerPilot recipes at once.",
                 f"{BASE}print/", body, robots="noindex")


def index_json(recipes):
    rows = []
    for r in recipes:
        ing = " ".join(sorted({(i.get("name") or "").lower() for i in r["ingredients"]}))
        rows.append([r["slug"], r["title"], (r.get("description") or "")[:160], r["meal_type"],
                     (r.get("cuisine") or "").lower(), r["cuisine_nice"],
                     [d for d, _ in DIETS if d in r["diets"]], r.get("tt") or 0, r.get("difficulty") or "",
                     r.get("tier") or 0, 1 if r.get("kf") else 0, 1 if r.get("op") else 0, ing])
    return json.dumps({"fields": ["slug", "title", "desc", "meal", "cuisine", "cuisineName", "diets", "time",
                                  "diff", "tier", "kid", "pot", "ing"], "rows": rows},
                      ensure_ascii=False, separators=(",", ":"))


def update_sitemap(recipes):
    path = ROOT / "sitemap.xml"
    text = path.read_text()
    text = re.sub(r"\s*<url><loc>https://clubhouseapps\.com/dinnerpilot/recipes/[^<]*</loc>.*?</url>", "", text)
    urls = [f"{SITE}{BASE}"] + [f"{SITE}{BASE}{r['slug']}/" for r in recipes]
    block = "".join(f"\n  <url><loc>{u}</loc><lastmod>{UPDATED_ISO}</lastmod></url>" for u in urls)
    text = text.replace("\n</urlset>", "</urlset>").replace("</urlset>", block + "\n</urlset>", 1)
    path.write_text(text)


def main():
    recipes = load()
    OUT.mkdir(parents=True, exist_ok=True)
    # Remove recipe folders from an earlier build that are no longer in the catalog.
    keep = {r["slug"] for r in recipes} | {"print"}
    stale = [d for d in OUT.iterdir() if d.is_dir() and d.name not in keep]
    removed = 0
    for d in stale:
        try:
            shutil.rmtree(d)
            removed += 1
        except OSError:
            print(f"could not remove dinnerpilot/recipes/{d.name}/ (no longer in the catalog: delete it by hand)")
    by_group = {}
    for r in recipes:
        by_group.setdefault((r["meal_type"], r.get("cuisine")), []).append(r)
        by_group.setdefault((r["meal_type"], None), []).append(r)
    for r in recipes:
        d = OUT / r["slug"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(recipe_page(r, related_for(r, by_group)))
    (OUT / "print").mkdir(exist_ok=True)
    (OUT / "print/index.html").write_text(print_page())
    (OUT / "index.html").write_text(index_page(recipes))
    (OUT / "recipes.json").write_text(index_json(recipes))
    update_sitemap(recipes)
    print(f"{len(recipes)} recipes written to dinnerpilot/recipes/ ({removed} old pages removed)")


if __name__ == "__main__":
    main()
