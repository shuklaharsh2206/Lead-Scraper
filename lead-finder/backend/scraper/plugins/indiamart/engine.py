import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from scraper.base import BaseScraperEngine, LeadResult
from urllib.parse import quote_plus
import time
import re
import json


_SKIP_HOSTS = (
    'seller.indiamart.com',
    'help.indiamart.com',
    'lens.indiamart.com',
    'export.indiamart.com',
    'my.indiamart.com',
    'm.indiamart.com',
)


def _is_valid_supplier_url(url: str) -> bool:
    if not url or 'indiamart.com' not in url:
        return False
    clean = url.split('?')[0].rstrip('/').lower()
    if any(host in clean for host in _SKIP_HOSTS):
        return False
    skip_patterns = (
        '/search', '/dir.', '/cat', '/buy-', '/sell-', '/trade',
        'javascript:', '#', '/corporate', '/privacy', '/terms',
        '/impcat/', '/indianservices/',
    )
    if any(s in clean for s in skip_patterns):
        return False
    if '/proddetail/' in clean:
        return True
    # Company profile: www.indiamart.com/company-slug/
    if re.match(
        r'https?://www\.indiamart\.com/[a-z0-9-]+/?$',
        clean,
        re.I,
    ):
        slug = clean.rsplit('/', 1)[-1]
        return slug not in ('', 'search', 'proddetail')
    return False


def _create_driver():
    """
    undetected-chromedriver bypasses IndiaMART bot detection.
    Same reason as JustDial — standard ChromeDriver gets blocked.
    """
    version_main = None
    try:
        import sys

        if sys.platform == "win32":
            import winreg

            for hive, subkey in (
                (winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Google\Chrome\BLBeacon"),
            ):
                try:
                    with winreg.OpenKey(hive, subkey) as key:
                        version, _ = winreg.QueryValueEx(key, "version")
                        version_main = int(str(version).split(".")[0])
                        break
                except OSError:
                    continue
    except Exception:
        pass

    options = uc.ChromeOptions()
    options.add_argument('--start-maximized')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    driver = uc.Chrome(
        options=options,
        use_subprocess=True,
        version_main=version_main,
    )
    print(f"IndiaMART: Chrome version_main={version_main}")
    return driver


def _collect_supplier_urls(
    driver, keyword: str, location: str,
    total: int, progress_callback
) -> list:
    """
    Phase 1: collect IndiaMART supplier profile URLs.

    IndiaMART search URL format:
    https://www.indiamart.com/search.mp?ss={keyword}&cq={location}

    Supplier profile URLs contain '/proddetail/' or
    are direct company pages like:
    https://www.indiamart.com/company-name/

    We collect href links from supplier cards on search results.
    """
    kw = keyword.strip()
    loc = location.strip()
    query = f"{kw} {loc}".strip()
    search_urls = [
        f"https://dir.indiamart.com/search.mp?ss={quote_plus(query)}&prdsrc=1",
        (
            f"https://dir.indiamart.com/search.mp"
            f"?ss={quote_plus(kw)}&cq={quote_plus(loc)}&prdsrc=1"
        ),
    ]

    loaded = False
    for search_url in search_urls:
        print(f"IndiaMART Phase 1: loading {search_url}")
        driver.get(search_url)
        time.sleep(5)
        title = (driver.title or '').lower()
        if 'page not found' not in title:
            loaded = True
            break
        print(f"IndiaMART: search URL failed — title={driver.title!r}")

    if not loaded:
        print("IndiaMART: falling back to homepage search")
        driver.get("https://www.indiamart.com/")
        time.sleep(3)
        try:
            box = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((
                    By.CSS_SELECTOR, '#search_string, input[name="ss"]'
                ))
            )
            box.clear()
            box.send_keys(query)
            time.sleep(1.5)
            box.send_keys('\n')
            time.sleep(5)
        except Exception as e:
            print(f"IndiaMART: homepage search failed: {e}")

    print(f"IndiaMART: page title = {driver.title!r}")
    print(f"IndiaMART: url = {driver.current_url!r}")

    # Save diagnostic screenshot
    try:
        driver.save_screenshot('im_phase1_debug.png')
        print("IndiaMART: screenshot saved to im_phase1_debug.png")
    except Exception:
        pass

    # Wait for proddetail links if possible
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((
                By.XPATH, "//a[contains(@href,'/proddetail/')]"
            ))
        )
        print("IndiaMART: proddetail links found")
    except TimeoutException:
        print("IndiaMART: no proddetail links after wait")

    found = set()
    no_new = 0
    MAX_NO_NEW = 5
    start = time.time()
    MAX_TIME = 120

    # IndiaMART supplier link patterns to look for
    # These are the actual supplier/company profile URLs
    supplier_xpath_patterns = [
        "//a[contains(@href,'/proddetail/')]",
        "//a[contains(@href,'www.indiamart.com/') and not(contains(@href,'proddetail'))]",
        "//div[contains(@class,'supplierName')]//a",
        "//div[contains(@class,'prod-name')]//a",
        "//h2[contains(@class,'producttitle')]//a",
        "//a[contains(@class,'lcname')]",
    ]

    while (
        len(found) < total
        and (time.time() - start) < MAX_TIME
        and no_new < MAX_NO_NEW
    ):
        before = len(found)

        for xpath in supplier_xpath_patterns:
            try:
                links = driver.find_elements(By.XPATH, xpath)
                for link in links:
                    href = link.get_attribute('href')
                    if href and _is_valid_supplier_url(href):
                        clean = href.split('?')[0].rstrip('/')
                        found.add(clean)
            except Exception:
                continue

        after = len(found)
        if after > before:
            print(f"IndiaMART Phase 1: {after} URLs collected")
            no_new = 0
            progress_callback(
                25 + min(int((after / max(total, 1)) * 20), 20),
                "Finding suppliers",
                after
            )
        else:
            no_new += 1
            print(f"IndiaMART Phase 1: no new (attempt {no_new}/{MAX_NO_NEW})")

        if len(found) >= total:
            break

        # Scroll to load more results
        driver.execute_script(
            'window.scrollTo(0, document.body.scrollHeight);'
        )
        time.sleep(2)

    # Debug: print sample URLs found
    sample = list(found)[:3]
    print(f"IndiaMART Phase 1: sample URLs = {sample}")

    result = list(found)[:total]
    print(f"IndiaMART Phase 1: done — {len(result)} URLs collected")
    return result


def _extract_from_jsonld(html: str) -> dict:
    """Extract JSON-LD structured data from page."""
    m = re.search(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>'
        r'(.*?)</script>',
        html, re.S | re.I
    )
    if not m:
        return {}
    try:
        j = json.loads(m.group(1))
        if isinstance(j, list):
            return j[0]
        return j
    except Exception:
        return {}


def _extract_phone_from_html(html: str) -> str:
    """Regex fallback for Indian phone numbers."""
    phones = set(re.findall(
        r'\+91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9]\d{9})(?!\d)',
        html
    ))
    return ', '.join(phones)


def _scrape_supplier(driver, url: str) -> dict:
    """
    Phase 2: visit one IndiaMART supplier page and extract data.

    IndiaMART supplier pages have:
    - Company name in h1 or .company-name
    - Contact person name (owner/manager)
    - Phone number (sometimes behind "View Mobile No." button)
    - Address
    - Products/category
    - JSON-LD with Organization schema
    """
    result = {
        'name': '',
        'contact_person': '',
        'phone': '',
        'address': '',
        'city': '',
        'website': '',
        'category': '',
        'source_url': url
    }

    try:
        driver.get(url)

        # Wait for page content
        try:
            WebDriverWait(driver, 10).until(
                EC.any_of(
                    EC.presence_of_element_located((
                        By.CSS_SELECTOR,
                        'script[type="application/ld+json"]'
                    )),
                    EC.presence_of_element_located(
                        (By.TAG_NAME, 'h1')
                    )
                )
            )
        except Exception:
            pass

        time.sleep(1)
        html = driver.page_source

        # PRIMARY: JSON-LD
        jld = _extract_from_jsonld(html)
        if jld:
            result['name'] = jld.get('name', '')
            result['phone'] = jld.get('telephone', '') or ''
            result['website'] = jld.get('url', '') or ''
            adr = jld.get('address') or {}
            if isinstance(adr, dict):
                street = adr.get('streetAddress', '')
                locality = adr.get('addressLocality', '')
                result['city'] = adr.get('addressRegion', '')
                result['address'] = ', '.join(
                    [p for p in [street, locality] if p]
                )

        # FALLBACK: company name from DOM
        GENERIC = {'indiamart', 'india mart', ''}
        if not result['name'] or result['name'].lower() in GENERIC:
            for sel in [
                'h1.company-name',
                '.sup-name h1',
                'h1[class*="company"]',
                'h1[class*="name"]',
                '.lft h1',
                'h1'
            ]:
                try:
                    el = driver.find_element(By.CSS_SELECTOR, sel)
                    txt = el.text.strip()
                    if txt and txt.lower() not in GENERIC:
                        result['name'] = txt
                        break
                except Exception:
                    continue

        # FALLBACK: name from page title
        if not result['name'] or result['name'].lower() in GENERIC:
            try:
                title = driver.title or ''
                candidate = re.split(r'[-|:—]', title)[0].strip()
                candidate = re.sub(
                    r'\bIndiaMART\b|\bIndiaMart\b', '',
                    candidate, flags=re.I
                ).strip(' -|,')
                if candidate:
                    result['name'] = candidate
            except Exception:
                pass

        # CONTACT PERSON name (owner/manager — key differentiator)
        for sel in [
            '[class*="contact-person"]',
            '[class*="contactname"]',
            '[class*="person-name"]',
            '.prsn-name',
            '[class*="owner"]',
            'span[itemprop="name"]',
            '[class*="cnt-person"]',
        ]:
            try:
                el = driver.find_element(By.CSS_SELECTOR, sel)
                txt = el.text.strip()
                if txt and len(txt) > 2:
                    result['contact_person'] = txt
                    break
            except Exception:
                continue

        # Try "View Mobile No." button to reveal phone
        if not result['phone']:
            try:
                view_phone_btns = driver.find_elements(
                    By.XPATH,
                    "//*[contains(text(),'View Mobile') or "
                    "contains(text(),'view mobile') or "
                    "contains(text(),'Mobile No') or "
                    "contains(@class,'view-mob')]"
                )
                if view_phone_btns:
                    driver.execute_script(
                        'arguments[0].click();',
                        view_phone_btns[0]
                    )
                    time.sleep(1.5)
                    html = driver.page_source
            except Exception:
                pass

        # FALLBACK: phone from tel: link
        if not result['phone']:
            try:
                tel = driver.find_element(
                    By.CSS_SELECTOR, 'a[href^="tel:"]'
                )
                result['phone'] = (
                    tel.get_attribute('href')
                    .replace('tel:', '')
                    .strip()
                )
            except Exception:
                result['phone'] = _extract_phone_from_html(html)

        # FALLBACK: address from DOM
        if not result['address']:
            for sel in [
                '[class*="address"]',
                '[class*="sup-add"]',
                'address',
                '[itemprop="address"]',
                '[class*="location"]',
            ]:
                try:
                    el = driver.find_element(By.CSS_SELECTOR, sel)
                    txt = el.text.strip()
                    if txt and len(txt) > 5:
                        result['address'] = txt
                        break
                except Exception:
                    continue

        # Category from page
        for sel in [
            '[class*="category"]',
            '[class*="product-name"]',
            '.catg-name',
            '[class*="prod-cat"]',
        ]:
            try:
                el = driver.find_element(By.CSS_SELECTOR, sel)
                txt = el.text.strip()
                if txt:
                    result['category'] = txt
                    break
            except Exception:
                continue

        print(
            f"IndiaMART Phase 2: {result['name']!r} | "
            f"person: {result['contact_person']!r} | "
            f"phone: {result['phone'] or 'none'}"
        )

    except WebDriverException as e:
        print(f"IndiaMART profile WebDriver error {url}: {e}")
    except Exception as e:
        print(f"IndiaMART profile error {url}: {e}")

    return result


class IndiaMArtEngine(BaseScraperEngine):

    SOURCE_ID = "indiamart"
    DISPLAY_NAME = "IndiaMART"

    def validate_inputs(self, keyword: str, location: str):
        if not keyword.strip():
            return False, "Keyword cannot be empty"
        if not location.strip():
            return False, "Location cannot be empty"
        return True, ""

    def run(
        self,
        keyword: str,
        location: str,
        total: int,
        progress_callback,
        lead_callback=None,
        radius: str | None = None,
        lat: float | None = None,
        lng: float | None = None,
    ) -> list:

        progress_callback(10, "Initializing search", 0)

        driver = None
        results = []
        seen = set()

        try:
            driver = _create_driver()
            # Phase 1 — collect supplier URLs
            progress_callback(20, "Setting up search", 0)
            progress_callback(25, "Finding suppliers", 0)

            supplier_urls = _collect_supplier_urls(
                driver, keyword, location,
                total, progress_callback
            )

            if not supplier_urls:
                print("IndiaMART: no supplier URLs found in Phase 1")
                # Save debug screenshot
                try:
                    driver.save_screenshot('im_no_results.png')
                except Exception:
                    pass
                progress_callback(100, "Completed", 0)
                return []

            print(
                f"IndiaMART: {len(supplier_urls)} URLs "
                f"-> starting Phase 2"
            )
            progress_callback(45, "Extracting contact data", 0)

            # Phase 2 — scrape each supplier profile
            for i, url in enumerate(supplier_urls):
                try:
                    data = _scrape_supplier(driver, url)

                    # Skip if no name or generic/junk pages
                    name_lower = data['name'].strip().lower()
                    junk_names = {
                        'indiamart', 'india mart', 'sell on', 'lens',
                        'help', 'seller', 'export',
                    }
                    if (
                        not data['name']
                        or name_lower in junk_names
                        or name_lower.startswith('hello,')
                        or 'connect with verified' in name_lower
                    ):
                        continue

                    # Dedup by name + phone
                    key = (
                        data['name'].strip().lower(),
                        (data['phone'] or '').strip()
                    )
                    if key in seen:
                        continue
                    seen.add(key)

                    # Build domain
                    domain = None
                    if data['website']:
                        domain = (
                            data['website']
                            .replace('https://', '')
                            .replace('http://', '')
                            .replace('www.', '')
                            .split('/')[0]
                        )

                    # Store contact person in address field
                    # so it shows in the grid
                    address = data['address'] or ''
                    if data['contact_person']:
                        address = (
                            f"Contact: {data['contact_person']}"
                            + (f" | {address}" if address else '')
                        )

                    lead = LeadResult(
                        name=data['name'],
                        address=address or None,
                        phone_number=data['phone'] or None,
                        website=data['website'] or None,
                        domain=domain,
                        category=(
                            data['category'] or keyword
                        ),
                        location=location,
                        reviews_count=None,
                        reviews_average=None,
                        latitude=None,
                        longitude=None,
                        source="indiamart",
                        source_url=url,
                    )
                    results.append(lead)

                    # Stream to frontend immediately
                    if lead_callback:
                        try:
                            lead_callback(lead)
                        except Exception as e:
                            print(f"lead_callback error: {e}")

                    pct = 45 + int(
                        (i / len(supplier_urls)) * 45
                    )
                    progress_callback(
                        min(pct, 89),
                        "Extracting contact data",
                        len(results)
                    )

                    time.sleep(0.5)

                except Exception as e:
                    print(f"IndiaMART Phase 2 error {url}: {e}")
                    continue

        except Exception as e:
            print(f"IndiaMART engine fatal error: {e}")

        finally:
            if driver is not None:
                try:
                    driver.quit()
                    print("IndiaMART: browser closed cleanly")
                except Exception:
                    pass

        progress_callback(100, "Completed", len(results))
        print(
            f"IndiaMART: finished — {len(results)} leads extracted"
        )
        return results
