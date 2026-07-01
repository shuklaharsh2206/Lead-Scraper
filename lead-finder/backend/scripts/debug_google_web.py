import sys
sys.path.insert(0, ".")

from scraper.browser import chrome_session
from pipeline.google_search import _run_google_query

queries = [
    '"GNest Interiors" Noida site:justdial.com',
    'Dezign2build Noida',
    '"SLB Home and Interior" Noida',
]

with chrome_session(interactive=True) as driver:
    for q in queries:
        _run_google_query(driver, q)
        rows = driver.execute_script(
            """
            return Array.from(document.querySelectorAll('h3'))
              .map(h3 => {
                const a = h3.closest('a[href^="http"]');
                if (!a) return null;
                return {title: (h3.innerText||'').slice(0,70), href: a.href.split('?')[0]};
              }).filter(Boolean);
            """
        ) or []
        print("Q:", q)
        for r in rows[:6]:
            print(" ", r.get("href", "")[:90])
        print()
