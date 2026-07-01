import requests
from bs4 import BeautifulSoup

def slug(t):
    return t.strip().lower().replace(" ", "-")

def keyword_variants(keyword: str) -> list[str]:
    base = slug(keyword)
    out: list[str] = []
    def add(v: str):
        if v and v not in out:
            out.append(v)
    add(base)
    if not base.endswith("s"):
        add(base + "s")
    for prefix in ("home-", "local-"):
        add(prefix + base)
        if not base.endswith("s"):
            add(prefix + base + "s")
    words = base.split("-")
    if len(words) > 1:
        add("-".join(words[:-1]) + "-" + words[-1] + ("s" if not words[-1].endswith("s") else ""))
    return out

def find_listing(keyword, location):
    loc = slug(location)
    for kw in keyword_variants(keyword):
        url = f"https://www.sulekha.com/{kw}/{loc}"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
        h3 = len(BeautifulSoup(r.text, "html.parser").find_all("h3"))
        if h3 >= 3:
            return url, h3
    return None, 0

for kw, loc in [("plumber", "Mumbai"), ("interior designer", "Mumbai"), ("plumber", "New Delhi")]:
    url, h3 = find_listing(kw, loc)
    print(kw, loc, "->", url, h3)
