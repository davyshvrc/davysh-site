"""Self-check of the built store: python3 scripts/test_store.py"""
import json
import re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
cat = {p["id"]: p for p in json.loads((R / "catalog.json").read_text(encoding="utf-8"))}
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
        assert ("$%g" % cat[pid]["price"] if cat[pid]["price"] else "Free") in now or "+" in now, f"{f}: {pid} shows {now}"
    m = re.search(r'data-buy="(\w+)"', t)
    if m:
        p = cat[m[1]]
        assert f'<span class="pd-amount">{"$%g" % p["price"] if p["price"] else "Free"}</span>' in t, f"{f}: price differs from catalog.json"
        assert f'/buy?link[]={p["id"]}&' in t, f"{f}: buy link of another product"
for pid, g in goods.items():
    assert exists(g["u"]) and g["p"] == cat[pid]["price"] and all(v[1] == x["price"] for v, x in zip(g.get("v", {}).values(), cat[pid]["variants"])), pid
doors = re.findall(r"From <strong>(\$[\d,]+)</strong>", (R / "index.html").read_text(encoding="utf-8"))
rates = re.search(r"vatars from (\$[\d,]+), worlds from (\$[\d,]+)", (R / "commissions/index.html").read_text(encoding="utf-8"))
assert doors == list(rates.groups()), f"home shows commissions from {doors}, /commissions/ from {rates.groups()}"
print(f"store: ok ({len(pages)} pages, {len(goods)} products in the cart file)")
