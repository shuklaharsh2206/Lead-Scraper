import sys
sys.path.insert(0, ".")

from scraper.browser import chrome_session
from pipeline.google_search import (
    search_linkedin_profiles,
    build_linkedin_query,
    build_decision_maker_query,
    _extract_profiles_from_serp,
    _run_google_query,
)
from pipeline.designations import is_decision_maker

keyword = "interior Designe"
location = "Noida"

print("Query:", build_linkedin_query(keyword, location))
print("Fallback:", build_decision_maker_query(keyword, location))

with chrome_session(interactive=True) as driver:
    profiles = search_linkedin_profiles(driver, keyword, location, 10)
    print(f"\nFiltered DM profiles: {len(profiles)}")

    for q in [build_linkedin_query(keyword, location), build_decision_maker_query(keyword, location)]:
        print(f"\n--- Query: {q[:80]}...")
        if not _run_google_query(driver, q):
            print("Google query failed")
            continue
        raw = _extract_profiles_from_serp(driver, location)
        print(f"Raw SERP: {len(raw)}")
        for p in raw[:10]:
            ok = is_decision_maker(p.get("designation"), p.get("headline"))
            print(f"  [{'Y' if ok else 'N'}] {p.get('full_name')} | {p.get('headline')}")
