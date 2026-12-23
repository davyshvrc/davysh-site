"""Self-check for apply_store_links and line_of: python3 scripts/test_store_links.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_drops import apply_store_links, line_of  # noqa: E402

G = "https://davysh.gumroad.com/l/"
PAGE = f'<a href="{G}chromenoir">A</a><a href="{G}chromenoir2">B</a>{{"url":"{G}chromenoir"}}'


def run(root, links):
    cfg_path = root / "store-links.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    cfg["links"] = links
    cfg_path.write_text(json.dumps(cfg))
    apply_store_links(root)
    return (root / "index.html").read_text()


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / "index.html").write_text(PAGE)
    j1, j2 = "https://jinxxy.com/Davysh/abc12", "https://jinxxy.com/Davysh/xyz9"

    shop, own = "https://davysh.com/shop/", "https://davysh.com/shop/chrome-noir-eyewear/"
    out = run(root, {"chromenoir": j1})
    assert out.count(j1) == 2 and f'"{shop}"' in out                      # longer permalink is not mixed up; unknown goes to the shop
    assert run(root, {"chromenoir": own}).count(own) == 2                 # Jinxxy page changed for ours
    out = run(root, {"chromenoir": j2})
    assert j1 not in out and out.count(j2) == 2                           # change of Jinxxy URL
    assert "gumroad" not in run(root, {"chromenoir": None})               # nothing is ever sent to Gumroad
    try:
        run(root, {"chromenoir": 'https://jinxxy.com/x"><script>'})
        raise AssertionError("bad URL accepted")
    except RuntimeError:
        pass
print("store links: ok")


def line(title, subtitle):
    return line_of({"title": title, "subtitle": subtitle})


assert line("Bella", "VRChat Avatar") == "Avatars"
assert line("LEVITÉ", "Luxury Nightclub World") == "Worlds"
assert line("Anything new", "Something unseen") == "Wearables & weapons"  # never dropped from the page
print("lines: ok")
