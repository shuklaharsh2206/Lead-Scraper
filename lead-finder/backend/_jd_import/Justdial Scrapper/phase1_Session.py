

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import csv

import os
import argparse

# Command-line args + env defaults
parser = argparse.ArgumentParser(description='Phase 1 - collect JustDial profile URLs')
parser.add_argument('--city', default=os.environ.get('CITY', 'delhi'))
parser.add_argument('--keyword', default=os.environ.get('KEYWORD', 'Tiles contractor'))
parser.add_argument('--strict-location', action='store_true', help='Verify each profile page address contains the requested city/state (slower)')
parser.add_argument('--verify-sample', type=int, default=0, help='If >0, limit number of profile pages to verify (for --strict-location); 0 = verify all')
parser.add_argument('--target', type=int, default=int(os.environ.get('TARGET_RESULTS', 500)), help='Target number of profile URLs to collect')
parser.add_argument('--max-time', type=int, default=int(os.environ.get('MAX_TIME_SECONDS', 600)), help='Max seconds to spend collecting')
parser.add_argument('--headless', action='store_true', help='Run browser headless')
parser.add_argument('--out', default=os.environ.get('OUTPUT_FILE', 'jd_profile_urls.csv'))
args = parser.parse_args()

CITY = args.city
KEYWORD = args.keyword
TARGET = args.target
MAX_TIME = args.max_time
HEADLESS = args.headless
OUTFILE = args.out

url = f"https://www.justdial.com/{CITY}/{KEYWORD.replace(' ', '-') }"

options = webdriver.ChromeOptions()
if HEADLESS:
    options.add_argument('--headless=new')
options.add_argument('--start-maximized')
options.add_argument('--disable-blink-features=AutomationControlled')
options.add_experimental_option('excludeSwitches', ['enable-automation'])
options.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

# Visit root to allow setting cookies and to interact with the location UI.
# We'll try two strategies, in order:
#  1) Type the requested CITY into the location box and select the autocomplete suggestion
#  2) Set the 'main_city' cookie as a fallback
# If the provided CITY matches a known state name, we'll iterate a small list of major cities
# for that state automatically and merge results.

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.keys import Keys

STATES_TO_CITIES = {
    'punjab': ['Ludhiana', 'Amritsar', 'Jalandhar', 'Patiala', 'Bathinda', 'Mohali', 'Hoshiarpur'],
    'maharashtra': ['Mumbai', 'Pune', 'Nagpur', 'Thane', 'Nashik', 'Aurangabad'],
    'gujarat': ['Ahmedabad', 'Surat', 'Vadodara', 'Rajkot'],
    'delhi': ['Delhi'],
    'haryana': ['Gurgaon', 'Faridabad', 'Panchkula'],
    'uttar pradesh': ['Lucknow', 'Kanpur', 'Noida', 'Agra'],
}

# Lightweight helper to normalize city/state key
def _norm(s):
    return (s or '').strip().lower()

# Try to set the location by typing into the site's location UI and selecting first suggestion
def set_location_via_ui(city_name):
    driver.get("https://www.justdial.com")
    time.sleep(1)
    xpath_candidates = [
        "//input[@id='srch_loc']",
        "//input[contains(@placeholder,'Search') and @type='text']",
        "//input[contains(@aria-label,'location') or contains(@aria-label,'Location')][@type='text']",
        "//input[contains(@class,'loc') and @type='text']",
        "//div[contains(@class,'fld loc')]//input",
    ]
    for xp in xpath_candidates:
        try:
            el = WebDriverWait(driver, 3).until(EC.element_to_be_clickable((By.XPATH, xp)))
            try:
                el.click()
            except Exception:
                driver.execute_script('arguments[0].click();', el)
            el.clear()
            el.send_keys(city_name)
            time.sleep(0.6)
            # Wait for suggestions to show up and click the first one
            suggestions_xp = "//ul[contains(@class,'searchlist')]/li | //ul[contains(@class,'srch_lst')]/li | //div[contains(@class,'autocomplete')]/div"
            try:
                suggestions = WebDriverWait(driver, 3).until(EC.visibility_of_any_elements_located((By.XPATH, suggestions_xp)))
                if suggestions:
                    suggestions[0].click()
                    time.sleep(1)
                    print(f"🔧 Selected location suggestion for '{city_name}' via UI")
                    return True
            except TimeoutException:
                # No suggestions — fallback to pressing Enter
                el.send_keys(Keys.ENTER)
                time.sleep(1)
                return True
        except Exception:
            continue
    return False

# Set cookie fallback
def set_location_cookie(city_name):
    try:
        driver.get("https://www.justdial.com")
        time.sleep(0.5)
        driver.add_cookie({'name': 'main_city', 'value': city_name, 'domain': '.justdial.com', 'path': '/'})
        print(f"🔧 Set location cookie: main_city={city_name}")
        return True
    except Exception as e:
        print("⚠️ Could not set location cookie:", e)
        return False

# Extract city slug from current URL (segment after domain)
def _current_city_from_url():
    try:
        parts = driver.current_url.split('/')
        if len(parts) > 3:
            return parts[3]
    except Exception:
        return ''
    return ''

# Core scraping loop (assumes search page is loaded)
def collect_urls_from_search_page(target=TARGET, max_time=MAX_TIME):
    found = set()
    start = time.time()
    no_new = 0
    MAX_NO_NEW = 6
    scroll_pause = 2
    page = 1
    try:
        while len(found) < target and (time.time() - start) < max_time and no_new < MAX_NO_NEW:
            cards = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
            before = len(found)
            for c in cards:
                href = c.get_attribute('href')
                if href:
                    found.add(href.split('?')[0])
            after = len(found)

            if after > before:
                print(f"✅ Collected {after} profiles so far (page {page})")
                no_new = 0
            else:
                no_new += 1
                print(f"...no new profiles on iteration (no_new={no_new})")

            # try to click Next
            try:
                next_el = None
                candidates = driver.find_elements(By.XPATH, "//a[contains(@rel,'next') or contains(translate(text(),'NEXT','next'),'next') or contains(@class,'next') or contains(@href,'page')]")
                for el in candidates:
                    try:
                        if el.is_displayed():
                            next_el = el
                            break
                    except Exception:
                        continue
                if next_el:
                    print('➡ Clicking Next page')
                    try:
                        next_el.click()
                        page += 1
                        time.sleep(4)
                        continue
                    except Exception:
                        driver.execute_script('arguments[0].click();', next_el)
                        page += 1
                        time.sleep(4)
                        continue
            except Exception:
                pass

            driver.execute_script('window.scrollTo(0, document.body.scrollHeight);')
            time.sleep(scroll_pause)

        # final pass
        cards = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
        for c in cards:
            href = c.get_attribute('href')
            if href:
                found.add(href.split('?')[0])
    except Exception as e:
        print('⚠️ Error during collection:', e)
    return found

# Decide whether CITY is a state name that we should expand into cities
is_state = _norm(CITY) in STATES_TO_CITIES
all_profile_urls = set()

if is_state:
    cities = STATES_TO_CITIES[_norm(CITY)]
    print(f"🔁 Detected state '{CITY}'. Iterating {len(cities)} major cities: {cities}")
    for ci in cities:
        print(f"--- Starting search for city: {ci} ---")
        # try UI selection first
        ok = set_location_via_ui(ci)
        if not ok:
            set_location_cookie(ci)
        search_url = f"https://www.justdial.com/{ci.replace(' ', '-')}/{KEYWORD.replace(' ', '-') }"
        print(f"🔎 Loading search URL: {search_url}")
        driver.get(search_url)
        time.sleep(3)
        current_city = _current_city_from_url()
        if current_city and current_city.lower() != ci.replace(' ', '-').lower():
            print(f"⚠️ Site shows '{current_city}' instead of requested '{ci}'. Continuing anyway.")
        urls = collect_urls_from_search_page()
        print(f"🎯 Collected {len(urls)} from {ci}")
        all_profile_urls.update(urls)

else:
    # single-city flow
    print(f"🔁 Treating '{CITY}' as a single location and attempting to set it.")
    ok = set_location_via_ui(CITY)
    if not ok:
        set_location_cookie(CITY)
    search_url = f"https://www.justdial.com/{CITY.replace(' ', '-')}/{KEYWORD.replace(' ', '-') }"
    print(f"🔎 Loading search URL: {search_url}")
    driver.get(search_url)
    time.sleep(3)
    current_city = _current_city_from_url()
    if current_city and current_city.lower() != CITY.replace(' ', '-').lower():
        print(f"⚠️ Site shows location '{current_city}' instead of requested '{CITY.replace(' ', '-')}'.")
        print("💡 Try passing a specific city or use a state name that maps to multiple cities for broader coverage.")
    all_profile_urls = collect_urls_from_search_page()

# Optional strict verification: visit each profile page and ensure address contains the requested city/state
if args.strict_location:
    print("🔎 Verifying profile addresses (this may be slow)...")

    def profile_matches_location(url, wanted_terms):
        try:
            driver.get(url)
            time.sleep(1.2)
            try:
                body = driver.find_element(By.TAG_NAME, 'body').text.lower()
            except Exception:
                body = driver.page_source.lower()
            for t in wanted_terms:
                if t.lower() in body:
                    return True
            return False
        except Exception as e:
            print('⚠️ Error verifying profile', url, e)
            return False

    wanted = set()
    # include normalized city and state terms
    wanted.add(_norm(CITY))
    if is_state:
        for ci in cities:
            wanted.add(_norm(ci))
    # also include state name itself (helps if search pages include state)
    wanted.add(_norm(CITY).split()[0])

    verified = set()
    count = 0
    for u in sorted(all_profile_urls):
        if args.verify_sample > 0 and count >= args.verify_sample:
            break
        # fast-pass: if URL contains city slug, accept it
        if _norm(CITY).replace(' ', '-') in u.lower() or any(_norm(ci).replace(' ', '-') in u.lower() for ci in (cities if is_state else [CITY])):
            verified.add(u)
            count += 1
            continue
        match = profile_matches_location(u, wanted)
        if match:
            verified.add(u)
        count += 1
        time.sleep(0.4)

    print(f"✅ Verification complete: {len(verified)}/{len(all_profile_urls)} matched requested location")
    profile_urls = set(verified)
else:
    profile_urls = set(all_profile_urls)

start = time.time()
no_new = 0
MAX_NO_NEW = 6
scroll_pause = 2
page = 1

try:
    while len(profile_urls) < TARGET and (time.time() - start) < MAX_TIME and no_new < MAX_NO_NEW:
        # find profile links on current view
        cards = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
        before = len(profile_urls)
        for c in cards:
            href = c.get_attribute('href')
            if href:
                clean_url = href.split('?')[0]
                profile_urls.add(clean_url)
        after = len(profile_urls)

        if after > before:
            print(f"✅ Collected {after} profiles so far (page {page})")
            no_new = 0
        else:
            no_new += 1
            print(f"...no new profiles on iteration (no_new={no_new})")

        # try to click a 'Next' link if present to move through paginated results
        try:
            next_el = None
            candidates = driver.find_elements(By.XPATH, "//a[contains(@rel,'next') or contains(translate(text(),'NEXT','next'),'next') or contains(@class,'next') or contains(@href,'page')]")
            for el in candidates:
                try:
                    if el.is_displayed():
                        next_el = el
                        break
                except Exception:
                    continue
            if next_el:
                print('➡ Clicking Next page')
                try:
                    next_el.click()
                    page += 1
                    time.sleep(4)
                    continue
                except Exception:
                    # sometimes Next requires script click
                    driver.execute_script('arguments[0].click();', next_el)
                    page += 1
                    time.sleep(4)
                    continue
        except Exception:
            pass

        # otherwise scroll down and wait for lazy loading
        driver.execute_script('window.scrollTo(0, document.body.scrollHeight);')
        time.sleep(scroll_pause)

    # final collection pass in case some elements loaded after waiting
    cards = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
    for c in cards:
        href = c.get_attribute('href')
        if href:
            profile_urls.add(href.split('?')[0])

finally:
    driver.quit()

print(f"✅ Done. Found {len(profile_urls)} valid business URLs (target was {TARGET})")

with open(OUTFILE, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['business_url'])
    for u in sorted(profile_urls):
        writer.writerow([u])

print('Saved to', OUTFILE)
print('Tip: rerun with --target <n> or set TARGET_RESULTS env var')