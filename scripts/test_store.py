"""Self-check of the built store: python3 scripts/test_store.py [the date given to build_store.py]"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_store import load_catalog, money  # noqa: E402

R = Path(__file__).resolve().parent.parent
items, sale = load_catalog(*sys.argv[1:2])
cat = {p["id"]: p for p in items}
goods = json.loads((R / "shop/products.json").read_text(encoding="utf-8"))
pages = [p for p in R.rglob("*.html") if ".git" not in p.parts]
exists = lambda u: (R / u.strip("/") / "index.html").exists() or (R / u.strip("/")).is_file()
for f in pages:
    t = f.read_text(encoding="utf-8")
    assert not re.search(r'href="[^"]*gumroad', t), f"{f}: link to Gumroad"
    assert not re.search("[\x00-\x08]|undefined|None<", t), f"{f}: broken text"
    assert "store.js" in t and "https://payhip.com;" in t.split("img-src", 1)[1][:120], f"{f}: no cart, or photos blocked"
    for u in re.findall(r'(?:href|src)="(?:https://davysh\.com)?(/[^"#?]*)', t):
        assert u == "/" or exists(u), f"{f}: dead link {u}"
    for tag in ("span", "s", "div", "a", "p"):
        assert len(re.findall(rf"<{tag}[ >]", t)) == t.count(f"</{tag}>"), f"{f}: unbalanced <{tag}>"
    for pid, shown in re.findall(r'data-price="(\w+)">((?:<s>.*?</s>|[^<])*</span>)', t):
        now = re.sub("<s>.*?</s>", "", shown)
        assert (money(cat[pid]["price"]) if cat[pid]["price"] else "Free") in now or "+" in now, f"{f}: {pid} shows {now}"
    m = re.search(r'data-buy="(\w+)"', t)
    if m:
        p = cat[m[1]]
        assert f'<span class="pd-amount">{money(p["price"]) if p["price"] else "Free"}</span>' in t, f"{f}: price differs from catalog.json"
        assert f'/buy?link[]={p["id"]}&' in t, f"{f}: buy link of another product"
for pid, g in goods.items():
    assert exists(g["u"]) and g["p"] == cat[pid]["price"] and all(v[1] == x["price"] for v, x in zip(g.get("v", {}).values(), cat[pid]["variants"])), pid
for f in ("index.html", "shop/index.html"):
    assert ("Winter sale" in (R / f).read_text(encoding="utf-8")) == bool(sale), f"{f}: sale line does not match the date"
before, during, after = (dict((p["slug"], p) for p in load_catalog(d)[0]) for d in ("2026-12-26T04:59+00:00", "2026-12-26T05:00+00:00", "2027-01-05T05:00+00:00"))
assert before == after and before["ghost"]["price"] == 30 and during["ghost"]["price"] == 21 and during["ghost"]["was"] == 30
assert [v["price"] for v in during["suite-nile"]["variants"]] == [14.4, 28.8]
assert all(during[s] == before[s] for s in ("suite-noire", "sneaker-collection", "67-glasses")), "pay-what-you-want or bundle on sale"
doors = re.findall(r"From <strong>(\$[\d,]+)</strong>", (R / "index.html").read_text(encoding="utf-8"))
rates = re.search(r"vatars from (\$[\d,]+), worlds from (\$[\d,]+)", (R / "commissions/index.html").read_text(encoding="utf-8"))
assert doors == list(rates.groups()), f"home shows commissions from {doors}, /commissions/ from {rates.groups()}"
print(f"store: ok ({len(pages)} pages, {len(goods)} products in the cart file)")
