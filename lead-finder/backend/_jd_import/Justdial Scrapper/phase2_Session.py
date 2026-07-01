from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, WebDriverException
import time
import csv
import json
import re

INPUT = 'jd_profile_urls.csv'
OUTPUT = 'justdial_contractors_selenium.csv'

# Toggle headless for debugging. Set to False to watch the browser open pages.
HEADLESS = False

def create_driver(headless: bool):
    opts = webdriver.ChromeOptions()
    if headless:
        opts.add_argument('--headless=new')
    # Use a common User-Agent to reduce bot detection
    opts.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                      'AppleWebKit/537.36 (KHTML, like Gecko) '
                      'Chrome/121.0.0.0 Safari/537.36')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-gpu')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--window-size=1200,900')
    # Try to make automation less obvious
    opts.add_experimental_option('excludeSwitches', ['enable-automation'])
    opts.add_experimental_option('useAutomationExtension', False)

    drv = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
    try:
        # try to remove navigator.webdriver flag
        drv.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })
    except Exception:
        pass
    return drv


# create driver
driver = create_driver(HEADLESS)

# create debug dirs
import os
debug_dir = os.path.join('raw_responses', 'selenium_debug')
os.makedirs(debug_dir, exist_ok=True)

def extract_from_jsonld(html):
    m = re.search(r'<script[^>]type=["\']application/ld\+json["\'][^>]>(.*?)</script>', html, re.S|re.I)
    if not m:
        return None
    try:
        j = json.loads(m.group(1))
        if isinstance(j, list):
            return j[0]
        return j
    except Exception:
        return None


def extract_phone_from_html(html):
    phones = set(re.findall(r"\+91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9]\d{9})(?!\d)", html))
    return ", ".join(phones)


with open(OUTPUT, 'w', newline='', encoding='utf-8') as out:
    writer = csv.writer(out)
    writer.writerow(['Business Name', 'Company Name', 'Phone', 'Address', 'City', 'Category', 'Website', 'Source URL'])

    with open(INPUT, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            url = row.get('business_url')
            if not url:
                continue
            try:
                # try to load with Selenium; retry per-URL to handle transient issues
                per_attempt = 0
                max_attempts = 3
                html = None
                while per_attempt < max_attempts and not html:
                    per_attempt += 1
                    try:
                        driver.get(url)
                        # wait for either JSON-LD script or an h1 to appear
                        from selenium.webdriver.support.ui import WebDriverWait
                        from selenium.webdriver.support import expected_conditions as EC

                        try:
                            WebDriverWait(driver, 10).until(
                                EC.any_of(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, 'script[type="application/ld+json"]')),
                                    EC.presence_of_element_located((By.TAG_NAME, 'h1'))
                                )
                            )
                        except Exception:
                            # element not found within timeout; continue to grab page_source anyway
                            pass

                        # after wait, grab page source
                        html = driver.page_source
                    except WebDriverException as e:
                        # if the browser window closed or crashed, recreate it and retry
                        msg = str(e)
                        print('WebDriver exception:', msg)
                        try:
                            driver.quit()
                        except Exception:
                            pass
                        driver = create_driver(HEADLESS)
                        time.sleep(2)
                        continue

                # Save a small debug snapshot
                safe_name = re.sub(r'[^0-9A-Za-z]', '_', url)[:80]
                ss_path = os.path.join(debug_dir, f"{safe_name}.png")
                try:
                    driver.save_screenshot(ss_path)
                except Exception:
                    pass
                src_path = os.path.join(debug_dir, f"{safe_name}.html")
                try:
                    with open(src_path, 'w', encoding='utf-8') as fh:
                        fh.write(html)
                except Exception:
                    pass

                # Print debug info to console
                print('DEBUG: current_url=', driver.current_url)
                print('DEBUG: page snippet=', html[:200].replace('\n', ' '))

                # Try JSON-LD
                jld = extract_from_jsonld(html) if html else None
                name = company_name = phone = address = city = website = ''
                if jld:
                    name = jld.get('name') or name
                    # company / brand fields
                    company_name = jld.get('alternateName') or ''
                    brand = jld.get('brand') or jld.get('publisher') or None
                    if isinstance(brand, dict):
                        company_name = company_name or brand.get('name') or company_name
                    elif isinstance(brand, str):
                        company_name = company_name or brand

                    phone = jld.get('telephone') or phone
                    adr = jld.get('address') or {}
                    if isinstance(adr, dict):
                        street = adr.get('streetAddress','')
                        locality = adr.get('addressLocality','')
                        city = adr.get('addressRegion','') or city
                        address = ', '.join([p for p in [street, locality] if p])
                    website = jld.get('url') or website

                # If JSON-LD name is generic site name (e.g., 'Justdial'), try better sources
                GENERIC_SITE_NAMES = {'justdial', 'just dial', 'jd'}
                GENERIC_COMPANY_WORDS = {'architects','plumbers','contractors','interior designers','designers','consultants','builders','factory','services','shop','store','company','agency'}

                def is_generic_name(n):
                    if not n:
                        return True
                    s = n.strip().lower()
                    if s in GENERIC_SITE_NAMES:
                        return True
                    if len(s) < 3:
                        return True
                    # if name exactly a generic company word
                    if s in GENERIC_COMPANY_WORDS:
                        return True
                    return False

                if is_generic_name(name):
                    # try title tag first
                    try:
                        title = driver.title or ''
                        if title:
                            candidate = re.split(r'[-|\|:—|\|\|]', title)[0].strip()
                            # split by common separators and remove 'Justdial' suffix
                            candidate = re.sub(r"\bJustdial\b", '', candidate, flags=re.I).strip(' -|,')
                            if candidate and not is_generic_name(candidate):
                                name = candidate
                    except Exception:
                        pass

                    # try H1
                    if is_generic_name(name):
                        try:
                            h1 = driver.find_element(By.TAG_NAME, 'h1')
                            h1txt = h1.text.strip()
                            if h1txt and not is_generic_name(h1txt):
                                name = h1txt
                        except Exception:
                            pass

                    # try common selectors for business name
                    if is_generic_name(name):
                        try:
                            candidates = driver.find_elements(By.CSS_SELECTOR, '[class*="name"], [class*="title"], [itemprop="name"], .company-name, .business-name')
                            for c in candidates:
                                t = c.text.strip()
                                if t and not is_generic_name(t):
                                    name = t
                                    break
                        except Exception:
                            pass

                # Fallbacks for business name
                if not name:
                    try:
                        h1 = driver.find_element(By.TAG_NAME, 'h1')
                        name = h1.text.strip()
                    except Exception:
                        pass

                # Fallbacks for company_name (filter out phone-like values)
                if not company_name:
                    try:
                        candidates = driver.find_elements(By.CSS_SELECTOR, '[class*="company"], [class*="brand"], [class*="company-name"], [class*="brand-name"], [itemprop="brand"], [itemprop="alternateName"]')
                        phone_pattern = re.compile(r"\+?91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9][0-9]{9})(?!\d)")
                        for c in candidates:
                            text = c.text.strip()
                            if not text or len(text) < 3:
                                continue
                            # Skip values that look like phone numbers
                            if phone_pattern.search(text) or re.fullmatch(r"[0-9\s\-()+]{6,}", text):
                                continue
                            if text.lower() == 'justdial' or text.lower() == "this page isn’t working" or text.lower() == (name or '').lower():
                                continue
                            company_name = text
                            break
                    except Exception:
                        pass

                    if not company_name:
                        try:
                            meta = driver.find_element(By.CSS_SELECTOR, 'meta[property="og:site_name"], meta[name="og:site_name"], meta[name="publisher"]')
                            meta_val = meta.get_attribute('content') or ''
                            if meta_val and not re.search(r"\d{6}", meta_val):
                                company_name = meta_val
                        except Exception:
                            pass

                # Clean company_name if it contains phone fragments
                if company_name:
                    company_name = re.sub(r"\+?91[-\s]?[0-9]{10}", "", company_name).strip()
                    company_name = re.sub(r"[0-9\-\s()]{6,}", "", company_name).strip(" -,_")
                    if len(company_name) < 2:
                        company_name = ''

                if not phone:
                    # look for tel: links
                    try:
                        tel_el = driver.find_element(By.CSS_SELECTOR, 'a[href^="tel:"]')
                        phone = tel_el.get_attribute('href').replace('tel:', '')
                    except Exception:
                        phone = extract_phone_from_html(html or '')

                # Fallbacks
                if not name:
                    try:
                        h1 = driver.find_element(By.TAG_NAME, 'h1')
                        name = h1.text.strip()
                    except Exception:
                        pass

                if not phone:
                    # look for tel: links
                    try:
                        tel_el = driver.find_element(By.CSS_SELECTOR, 'a[href^="tel:"]')
                        phone = tel_el.get_attribute('href').replace('tel:', '')
                    except Exception:
                        phone = extract_phone_from_html(html or '')

                if not address:
                    # try address tag
                    try:
                        addr = driver.find_element(By.TAG_NAME, 'address')
                        address = addr.text.strip()
                    except Exception:
                        # try meta
                        try:
                            meta = driver.find_element(By.CSS_SELECTOR, 'meta[name="address"]')
                            address = meta.get_attribute('content')
                        except Exception:
                            # fallback: try to scrape common container with locality info
                            try:
                                p = driver.find_element(By.CSS_SELECTOR, '.jd-locality, .locality, .address')
                                address = p.text.strip()
                            except Exception:
                                pass

                category = 'Labour Contractors'

                # Clean company_name: drop generic category-like names or phone-like texts
                try:
                    if company_name:
                        company_name = company_name.strip()
                        low = company_name.lower()
                        if low in GENERIC_COMPANY_WORDS or any(tok in low for tok in GENERIC_COMPANY_WORDS):
                            company_name = ''
                        # if company_name looks like a phone or contains many digits, drop it
                        if re.search(r'\d{5,}', company_name):
                            company_name = ''
                except Exception:
                    company_name = company_name or ''

                # Ensure phone saved as text (prevent Excel scientific notation)
                if phone:
                    phone = phone.strip()
                    if not phone.startswith("'"):
                        phone = "'" + phone

                writer.writerow([name, company_name, phone, address, city, category, website, url])
                print('✔', name or url)

            except WebDriverException as e:
                print('❌ WebDriver error for', url, e)
                # save screenshot on error
                try:
                    driver.save_screenshot(os.path.join(debug_dir, 'webdriver_error.png'))
                except Exception:
                    pass
            except Exception as e:
                print('❌ Error for', url, e)

driver.quit()
print('Done. Output saved to', OUTPUT)