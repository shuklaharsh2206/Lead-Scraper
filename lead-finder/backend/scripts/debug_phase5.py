import sys
sys.path.insert(0, ".")

from scraper.browser import chrome_session
from pipeline.google_search import search_linkedin_profiles, normalize_keyword
from pipeline.contact_enrichment import enrich_profile_contacts

keyword = normalize_keyword("interior Designe")
location = "Noida"

with chrome_session(interactive=True) as driver:
    profiles = search_linkedin_profiles(driver, keyword, location, 5)
    print(f"DMs: {len(profiles)}\n")
    saved = 0
    for p in profiles:
        c = enrich_profile_contacts(driver, p, keyword, location)
        ok = bool(c.get("email") or c.get("phone"))
        if ok:
            saved += 1
        print(f"{p.get('full_name')} | {p.get('company')!r}")
        print(f"  email={c.get('email')} phone={c.get('phone')} web={c.get('website')}")
        print(f"  tags={c.get('source_tags')} saved={ok}\n")
    print(f"Would save: {saved}/{len(profiles)}")
