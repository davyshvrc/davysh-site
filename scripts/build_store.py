"""Builds the store pages of davysh.com from catalog.json (run by hand after a price or product change):
/shop/, one page per product, shop/products.json (read by the cart in store.js), the buy blocks of /ghost/ and
/scarlett-room/, every price marked data-price="<Payhip id>", and the shop part of sitemap.xml.

Payment happens on Payhip (shop.davysh.com). Payhip refuses automated reads, so catalog.json is the copy of its
prices and options: change a price there first, then here. The pages always carry the normal prices; sale.json holds
the dated sale, and store.js puts on the prices of shop/sale.json between its two dates."""
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_drops import ARROW, LINES, SITE, esc, line_of, replace_block  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CHECKOUT = "https://shop.davysh.com/buy?"
OWN_PAGE = {"ghost": "/ghost/", "scarlett-room": "/scarlett-room/"}
V = "10"


def cdn(name, w):
    # shortcut: photos come from Payhip's image server; copy them into the repo if it ever blocks other sites
    return f"https://payhip.com/cdn-cgi/image/format=auto,width={w}/https://pe56d.s3.amazonaws.com/{name}"


def page_of(p):
    return OWN_PAGE.get(p["slug"], f'/shop/{p["slug"]}/')


def money(n):
    return f"${n:g}" if n == int(n) else f"${n:.2f}"


def price_html(p):
    """'$30', 'From $18' or '$2+', with the previous price struck through when there is one."""
    many = len({v["price"] for v in p["variants"]}) > 1
    text = "Free" if p["pwyw"] and not p["price"] else money(p["price"]) + ("+" if p["pwyw"] else "")
    was = f'<s><span class="sr-only">was </span>{money(p["was"])}</s> ' if p.get("was") else ""
    return f'{"From " if many else ""}{was}{text}'


def checkout_url(p):
    url = f'{CHECKOUT}link[]={p["id"]}'
    if p["variants"]:
        url += f'&variant_combination[{p["id"]}]={p["variants"][0]["id"]}'
    if p["pwyw"]:
        url += f'&pwyw[{p["id"]}]={p["price"]:g}'
    return url + "&type=fallback_direct"


def rich(text):
    """Description line to HTML: plain text plus the links that came with it (\\x03url\\x04label\\x05)."""
    out = esc(text)
    def link(m):
        url = m[1].replace("http://", "https://")
        if re.match(r"https://payhip\.com/davysh/?$", url):
            url = "/shop/"
        return f'<a href="{url}"{"" if url[0] == "/" else " target=_blank rel=noopener"}>{m[2]}</a>'
    out = re.sub("\x03((?:https?://|mailto:)[^\x04\"<>]+)\x04([^\x05]*)\x05", link, out)
    return re.sub("[\x03-\x05]", "", out)


def lines_html(body):
    out, ul = [], False
    for kind, text in body:
        if (kind == "li") != ul:
            ul = not ul
            out.append("<ul>" if ul else "</ul>")
        out.append(f"<li>{rich(text)}</li>" if ul else f"<p>{rich(text)}</p>")
    return "".join(out) + ("</ul>" if ul else "")


def details(p):
    secs = [s for s in p["sections"]]
    if not secs:
        return ""
    first = secs[0][1] if not secs[0][0] else []
    rest = secs[1:] if first else secs
    if len(first) > 3 or (first and rest):
        rest = [["About", first]] + rest
    if not rest:
        return ""
    rows = "\n".join(f'        <details class="more"{" open" if i == 0 else ""}><summary>{esc(h or "About")}</summary><div>{lines_html(b)}</div></details>'
                     for i, (h, b) in enumerate(rest))
    return f"""
  <section class="sec pd-details" aria-labelledby="details-title">
    <div class="wrap">
      <div class="sec-head"><div class="sec-txt"><h2 id="details-title" class="sec-title split">Details</h2></div></div>
      <div class="mores">
{rows}
      </div>
    </div>
  </section>
  """


def price_line(p):
    was = f'<s class="was"><span class="sr-only">was </span>{money(p["was"])}</s>' if p.get("was") else ""
    off = f', {p["off"]}' if p.get("off") else ""
    return f'<span class="pd-amount">{money(p["price"]) if p["price"] else "Free"}</span>{was}<span class="pd-cur">USD{off}</span>'


def version_price(v):
    return f'{"<s>" + money(v["was"]) + "</s> " if v.get("was") else ""}{money(v["price"])}'


def sale_data(cat):
    """shop/sale.json: the sale prices, written by the same functions as the pages. Pay-what-you-want items and bundles stay out."""
    sale = json.loads((ROOT / "sale.json").read_text(encoding="utf-8"))
    out = {k: sale[k] for k in ("start", "end", "headline", "small")} | {"prices": {}, "buy": {}, "goods": {}}
    for p in copy.deepcopy(cat):
        if p["pwyw"] or p.get("solo"):
            continue
        off = sale["avatars" if line_of({"title": p["name"], "subtitle": p["kind"]}) == "Avatars" else "rest"]
        p["off"] = f'{off}% off {sale["until"]}'
        for x in [p] + p["variants"]:
            x["was"], x["price"] = x["price"], round(x["price"] * (100 - off) / 100, 2)
        out["prices"][p["id"]] = price_html(p)
        out["buy"][p["id"]] = {"line": price_line(p), "v": {v["id"]: version_price(v) for v in p["variants"]}}
        out["goods"][p["id"]] = {"p": p["price"], "v": {v["id"]: v["price"] for v in p["variants"]}}
    return out


def buy(p):
    pid = p["id"]
    opts = ""
    if p["variants"]:
        rows = "".join(
            f'<label class="vr"><input type="radio" name="v-{pid}" value="{v["id"]}"{" checked" if i == 0 else ""}><span>{esc(v["name"])}</span>'
            f'<b>{version_price(v)}</b></label>' for i, v in enumerate(p["variants"]))
        opts = f'<fieldset class="vrs"><legend class="label">Choose your version</legend>{rows}</fieldset>'
    if p["pwyw"]:
        opts = (f'<label class="pw"><span class="label">Pay what you want, {money(p["price"])} or more</span>'
                f'<span class="pw-in">$<input type="number" inputmode="decimal" min="{p["price"]:g}" step="1" value="{p["price"]:g}"></span></label>')
    add = "" if p.get("solo") else '<button class="btn btn-ghost" type="button" data-add>Add to cart</button>'
    label = "Get it free" if p["pwyw"] and not p["price"] else "Buy now"
    return f"""
      <div class="pd-buy" data-buy="{pid}">
        <p class="pd-price">{price_line(p)}</p>
        {opts}
        <div class="pd-ctas"><a class="btn" data-now href="{esc(checkout_url(p))}" data-goatcounter-click="click-buy-{p["slug"]}">{label} {ARROW}</a>{add}</div>
        <p class="pd-pay">Card or PayPal. Secure checkout on shop.davysh.com. Instant download.</p>
      </div>
      """


def bar(p):
    return (f'\n<aside class="pd-bar" aria-label="Quick buy">\n  <span class="pd-bar-name"><strong>{esc(p["name"])}</strong><span data-price="{p["id"]}">{price_html(p)}</span></span>\n'
            f'  <a class="btn btn-sm" data-now href="{esc(checkout_url(p))}" data-goatcounter-click="click-buy-{p["slug"]}-bar">Buy now</a>\n</aside>\n')


def thumb(p, drops):
    d = drops.get(p["gumroad"])
    if d and (d.get("image") or {}).get("srcset"):
        i = d["image"]
        return f'<img src="{i["src"]}" srcset="{i["srcset"]}" sizes="(min-width: 1100px) 300px, (min-width: 700px) 30vw, 46vw" width="600" height="600" alt="" loading="lazy" decoding="async">'
    n, w, h = p["images"][0]
    return f'<img src="{cdn(n, 640)}" width="640" height="{round(640 * h / w)}" alt="" loading="lazy" decoding="async">'


def card(p, drops, where):
    return (f'<li class="drop"><a class="drop-link" href="{page_of(p)}" data-goatcounter-click="click-shop-{p["slug"]}-{where}"><span class="drop-plate">{thumb(p, drops)}</span>'
            f'<span class="drop-name">{esc(p["name"])}</span><span class="drop-kind">{esc(p["kind"])}</span><span class="drop-price" data-price="{p["id"]}">{price_html(p)}</span></a></li>')


def head(title, desc, path, image, ld):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta name="theme-color" content="#030304">
<meta name="color-scheme" content="dark">
{CSP}
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="author" content="davysh">
<meta property="og:type" content="website">
<meta property="og:site_name" content="davysh">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{esc(image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@Davysh_VRC">
<link rel="icon" href="/brand/favicon.svg?v=33" type="image/svg+xml">
<link rel="icon" href="/brand/favicon-32.png?v=33" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="/brand/favicon-180.png?v=33">
<link rel="manifest" href="/site.webmanifest?v=33">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700&amp;family=Big+Shoulders+Display:wght@900&amp;display=swap">
<link rel="stylesheet" href="/styles.css?v={V}">
<script src="/boot.js?v={V}"></script>
<script src="/analytics.js" defer></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")}</script>
</head>
"""


TAIL = f'<script src="/pd.js" defer></script>\n<script src="/motion.js?v={V}" defer></script>\n<script src="/store.js?v={V}" defer></script>\n</body>\n</html>\n'


def summary(p):
    """First description line that is a sentence, without links."""
    for _, body in p["sections"]:
        for kind, text in body:
            text = re.sub("\x03[^\x04]*\x04|\x05", "", text)
            if kind == "p" and len(text) > 24 and not text.startswith("http"):
                return text
    return f'{p["name"]}, {p["kind"]} for VRChat by davysh.'


def clip(text, n=155):
    return text if len(text) <= n else text[: text.rfind(" ", 0, n)].rstrip(",.;:–—- ") + "…"


def product_page(p, group, siblings, drops):
    path = page_of(p)
    text = summary(p)
    shots = []
    for i, (n, w, h) in enumerate(p["images"]):
        wide = w > h * 1.15 or (i == 0 and w > h * .85)
        sizes = "(min-width: 900px) 55vw, 86vw" if wide else "(min-width: 900px) 28vw, 86vw"
        shots.append(f'<div class="pd-shot{" wide" if wide else ""}"><img src="{cdn(n, 1200)}" srcset="{cdn(n, 640)} 640w, {cdn(n, 1200)} 1200w" sizes="{sizes}" width="1200" height="{round(1200 * h / w)}" '
                     f'alt="{esc(p["name"])}, {esc(p["kind"])} by davysh, photo {i + 1}" {"fetchpriority=high" if i == 0 else "loading=lazy"} decoding="async"></div>')
    offers = [{"@type": "Offer", "name": v["name"], "price": v["price"], "priceCurrency": "USD", "url": SITE + path,
               "availability": "https://schema.org/InStock"} for v in (p["variants"] or [{"name": p["name"], "price": p["price"]}])]
    ld = {"@context": "https://schema.org", "@type": "Product", "name": p["name"], "description": clip(text, 300), "category": p["kind"],
          "image": [cdn(n, 1200) for n, _, _ in p["images"][:4]], "brand": {"@type": "Brand", "name": "davysh"}, "url": SITE + path,
          "offers": offers if len(offers) > 1 else offers[0]}
    title = f'{p["name"]} — {p["kind"]}{"" if "VRChat" in p["kind"] else " for VRChat"} | davysh'
    more = "".join(card(x, drops, "more") for x in siblings)
    return (head(title, clip(text), path, cdn(p["images"][0][0], 1200), ld) + f"""<body class="pd-page">
<a class="skip" href="#main">Skip to content</a>
{HEADER}

<main id="main">
  <div class="wrap">
  <article class="pd" aria-labelledby="pd-title">
    <nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="/">davysh</a></li><li><a href="/shop/">Shop</a></li><li><a href="/shop/#{anchor(group)}">{esc(group)}</a></li><li aria-current="page">{esc(p["name"])}</li></ol></nav>
    <div class="pd-media mixed" role="group" aria-label="{esc(p["name"])} photos">
      {"".join(shots)}
    </div>
    <div class="pd-panel">
      <h1 id="pd-title" class="pd-title{" long" if len(p["name"]) > 15 else ""}">{esc(p["name"])}<span class="pd-sub">{esc(p["kind"])}</span></h1>
      <p class="pd-desc">{esc(clip(text, 260))}</p>{buy(p)}<p class="pd-help">A question before you buy? <a href="https://discord.gg/SQxCcmQSXt" target="_blank" rel="noopener" data-goatcounter-click="click-discord-{p["slug"]}">Ask in Discord</a>.</p>
    </div>
  </article>
  </div>{details(p)}<section class="sec" aria-labelledby="more-title">
    <div class="wrap">
      <div class="sec-head"><div class="sec-txt"><h2 id="more-title" class="sec-title split">More {esc(group.lower())}</h2></div></div>
      <ul class="drop-grid">{more}</ul>
    </div>
  </section>
</main>
{bar(p)}
{FOOTER}
{TAIL}""")


def anchor(group):
    return re.sub(r"[^a-z]+", "-", group.lower()).strip("-")


def shop_page(groups, drops):
    n = sum(len(v) for v in groups.values())
    chips = "".join(f'<li><a href="#{anchor(g)}">{esc(g)}<span>{len(v)}</span></a></li>' for g, v in groups.items())
    blocks = "\n".join(f"""  <section class="sec shop-sec" id="{anchor(g)}" aria-labelledby="t-{anchor(g)}">
    <div class="wrap">
      <div class="sec-head"><div class="sec-txt"><h2 id="t-{anchor(g)}" class="sec-title split">{esc(g)}</h2></div></div>
      <ul class="drop-grid">{"".join(card(p, drops, "grid") for p in v)}</ul>
    </div>
  </section>""" for g, v in groups.items())
    desc = "Every davysh avatar, world and wearable for VRChat. Buy here with card or PayPal and download at once."
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "davysh shop", "numberOfItems": n,
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": SITE + page_of(p), "name": p["name"]}
                              for i, p in enumerate(x for v in groups.values() for x in v)]}
    return (head("Shop — VRChat avatars, worlds and wearables | davysh", desc, "/shop/", SITE + "/og.jpg?v=4", ld) + f"""<body class="shop-page">
<a class="skip" href="#main">Skip to content</a>
{HEADER.replace('<a href="/shop/"', '<a href="/shop/" aria-current="page"', 1)}

<main id="main">
  <div class="wrap shop-top">
    <h1 class="hero-title"><span class="ln"><span>The shop</span></span></h1>
    <p class="sec-lede">{desc}</p>
  </div>
  <nav class="chips" aria-label="Categories"><ul class="wrap">{chips}</ul></nav>
{blocks}
</main>

{FOOTER}
{TAIL}""")


def main():
    global CSP, HEADER, FOOTER
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    CSP = re.search(r'<meta http-equiv="Content-Security-Policy"[^>]*>', home)[0]
    HEADER = re.search(r'<header class="mast">.*?</header>', home, re.S)[0]
    FOOTER = re.search(r'<footer class="foot">.*?</footer>', home, re.S)[0]
    hidden = json.loads((ROOT / "drops-exclude.json").read_text(encoding="utf-8"))["exclude"]
    cat = [p for p in json.loads((ROOT / "catalog.json").read_text(encoding="utf-8")) if not {p["slug"].removesuffix("-legacy"), p["gumroad"]} & set(hidden)]
    drops = {d["url"].rsplit("/", 1)[1]: d for d in json.loads((ROOT / "drops.json").read_text(encoding="utf-8"))["drops"]}
    ids = [p["id"] for p in cat]
    assert len(ids) == len(set(ids)) and len({p["slug"] for p in cat}) == len(cat), "repeated id or slug in catalog.json"
    for p in cat:
        for x in [p] + p["variants"]:
            assert x["price"] >= 0 and x.get("was", 1e9) > x["price"], f'{p["slug"]}: bad price'

    groups = {}
    for p in cat:
        groups.setdefault(line_of({"title": p["name"], "subtitle": p["kind"]}), []).append(p)
    groups = {g: groups[g] for g in [n for n, _ in LINES] + ["Wearables & weapons"] if g in groups}

    out = ROOT / "shop"
    out.mkdir(exist_ok=True)
    keep = {p["slug"] for p in cat if p["slug"] not in OWN_PAGE}
    for old in out.glob("*/index.html"):
        if old.parent.name not in keep:
            old.unlink()
            old.parent.rmdir()
    write(out / "index.html", shop_page(groups, drops))
    for g, items in groups.items():
        for i, p in enumerate(items):
            block = {"buy": buy(p), "details": details(p), "bar": bar(p)}
            if p["slug"] in OWN_PAGE:
                path = ROOT / OWN_PAGE[p["slug"]].strip("/") / "index.html"
                for name, html in block.items():
                    replace_block(path, name, html)
                text = path.read_text(encoding="utf-8")
                offers = iter(p["variants"] or [p])
                text = re.sub(r'("@type":"Offer",(?:"name":"[^"]*",)?"price":)[\d.]+', lambda m: f'{m[1]}{next(offers)["price"]:g}', text)
                text = re.sub(r'(product:price:amount" content=")[\d.]+', lambda m: f'{m[1]}{p["price"]:g}', text)
                write(path, text)
            else:
                (out / p["slug"]).mkdir(exist_ok=True)
                write(out / p["slug"] / "index.html", product_page(p, g, [x for x in items[i + 1:] + items[:i]][:4], drops))

    by_id = {p["id"]: p for p in cat}
    for f in ["index.html", "ghost/index.html", "scarlett-room/index.html"]:
        text = (ROOT / f).read_text(encoding="utf-8")
        write(ROOT / f, re.sub(r'(data-price="(\w+)">)(?:<s>.*?</s>|[^<])*(</span>)(?:[^<]*</s>[^<]*</span>)*', lambda m: m[1] + price_html(by_id[m[2]]) + m[3], text))

    slim = {p["id"]: {k: v for k, v in {
        "n": p["name"], "k": p["kind"], "u": page_of(p), "i": (drops.get(p["gumroad"]) or {}).get("image", {}).get("srcset", "").split(" ")[0] or cdn(p["images"][0][0], 160),
        "p": p["price"], "w": p["pwyw"], "v": {v["id"]: [v["name"], v["price"]] for v in p["variants"]}}.items() if v or k == "p"}
        for p in cat if not p.get("solo")}
    write(out / "products.json", json.dumps(slim, ensure_ascii=False, separators=(",", ":")) + "\n")

    write(out / "sale.json", json.dumps(sale_data(cat), ensure_ascii=False, separators=(",", ":")) + "\n")

    urls = "".join(f"\n  <url><loc>{SITE}{u}</loc></url>" for u in ["/shop/"] + [page_of(p) for p in cat if p["slug"] not in OWN_PAGE])
    sm = ROOT / "sitemap.xml"
    write(sm, re.sub(r"(\n  <!-- shop -->.*)?\n?</urlset>", lambda m: f"\n  <!-- shop -->{urls}\n</urlset>", sm.read_text(encoding="utf-8"), count=1, flags=re.S))
    print(f'{len(cat)} products: ' + ", ".join(f"{g} {len(v)}" for g, v in groups.items()))


def write(path, text):
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
