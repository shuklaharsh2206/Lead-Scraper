"""Quick diagnostic for Decision Makers pipeline phases."""
import sys
sys.path.insert(0, ".")

from scraper.browser import chrome_session
from pipeline.google_search import search_linkedin_profiles, build_linkedin_query

keyword = "interior designer"
location = "Noida"

print("Query:", build_linkedin_query(keyword, location))

with chrome_session(interactive=True) as driver:
    profiles = search_linkedin_profiles(driver, keyword, location, 10)
    print(f"\nDecision makers found: {len(profiles)}")
    for p in profiles[:5]:
        print(f"  {p.get('full_name')} | {p.get('designation')} | {p.get('company')} | {p.get('linkedin_url')}")
