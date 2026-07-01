import sys
sys.path.insert(0, ".")

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import (
    _resolve_listing_url,
    _collect_proddetail_urls,
    _scrape_proddetail,
)

kw, loc = sys.argv[1], sys.argv[2]

with chrome_session(interactive=True, visible_only=True) as driver:
    url = _resolve_listing_url(driver, kw, loc)
    print("listing:", (url or "")[:100])
    if not url:
        sys.exit(1)
    urls = _collect_proddetail_urls(driver, url, 5)[:5]
    print("urls:", len(urls))
    for u in urls:
        r = _scrape_proddetail(driver, u, kw, loc)
        if not r:
            print("FAIL", u[:70])
            continue
        print(
            "OK",
            (r.company_name or "")[:50],
            r.phone,
            r.reviews_average,
        )
