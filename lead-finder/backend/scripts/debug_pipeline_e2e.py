"""End-to-end test for first 3 decision makers."""
import sys
sys.path.insert(0, ".")

from scraper.browser import chrome_session
from pipeline.google_search import search_linkedin_profiles, search_company_website
from pipeline.website_contact import scrape_website_contacts
from services.progress_service import interruptible_sleep

keyword = "interior designer"
location = "Noida"

with chrome_session(interactive=True) as driver:
    profiles = search_linkedin_profiles(driver, keyword, location, 5)
    print(f"DMs: {len(profiles)}\n")
    saved = 0
    for p in profiles:
        company = p.get("company") or ""
        name = p.get("full_name") or ""
        discovered = search_company_website(driver, company, location, person_name=name, keyword=keyword)
        interruptible_sleep(2)
        email = phone = None
        if discovered:
            c = scrape_website_contacts(discovered)
            email, phone = c.get("email"), c.get("phone")
        ok = bool(email or phone)
        if ok:
            saved += 1
        print(f"{name} | {p.get('designation')}")
        print(f"  company={company!r} website={discovered}")
        print(f"  email={email} phone={phone} saved={ok}\n")
    print(f"Would save: {saved}/{len(profiles)}")
