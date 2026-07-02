import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from scraper.base import BaseScraperEngine, LeadResult
import time
import re
import json


def _create_driver():
    """
    Use undetected-chromedriver to bypass JustDial bot detection.
    Standard ChromeDriver returns blank pages on JustDial 2025.
    undetected-chromedriver patches the driver to avoid detection.
    """
    version_main = None
    try:
        import subprocess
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
    print(f"JustDial: Chrome version_main={version_main}")
    return driver


def _city_for_url(city: str) -> str:
    """Strip a trailing PIN/postal code — JustDial's URL slug and location
    autocomplete only recognize a plain city name, e.g. "Noida", not
    "Noida 201309" (which 404s / falls back to the wrong city entirely)."""
    stripped = re.sub(r"\s+\d{4,}\s*$", "", city.strip())
    return stripped if stripped else city.strip()


def _collect_profile_urls(
    driver, city: str, keyword: str,
    total: int, progress_callback
) -> list:
    """
    Phase 1: Collect individual business profile URLs.
    JustDial business profile URLs contain '_BZDET'.
    These are the individual pages with full business data.
    """
    from selenium.webdriver.common.keys import Keys

    # Step A: set location via UI first (like phase1_Session.py)
    city_clean = _city_for_url(city)
    kw_slug = keyword.strip().replace(' ', '-')

    print(f"JustDial: visiting homepage to set location: {city_clean}")
    driver.get("https://www.justdial.com")
    time.sleep(2)
    _dismiss_popups(driver)

    location_set = False
    location_xpaths = [
        "//input[@id='srch_loc']",
        "//input[contains(@placeholder,'Location')]",
        "//input[contains(@class,'loc')]",
        "//div[contains(@class,'location')]//input",
    ]
    for xp in location_xpaths:
        try:
            loc_input = WebDriverWait(driver, 4).until(
                EC.element_to_be_clickable((By.XPATH, xp))
            )
            loc_input.click()
            time.sleep(0.3)
            loc_input.clear()
            loc_input.send_keys(city_clean)
            time.sleep(1)

            suggestion_xps = [
                "//ul[contains(@class,'searchlist')]/li",
                "//ul[contains(@class,'srch_lst')]/li",
                "//div[contains(@class,'autocomplete')]//li",
                "//ul[@role='listbox']/li",
            ]
            for sxp in suggestion_xps:
                try:
                    suggestions = WebDriverWait(driver, 3).until(
                        EC.visibility_of_any_elements_located(
                            (By.XPATH, sxp)
                        )
                    )
                    if suggestions:
                        suggestions[0].click()
                        time.sleep(1)
                        location_set = True
                        print(f"JustDial: location set via UI to {city_clean}")
                        break
                except Exception:
                    continue

            if location_set:
                break

            loc_input.send_keys(Keys.ENTER)
            time.sleep(1)
            location_set = True
            print("JustDial: location set via Enter key")
            break

        except Exception as e:
            print(f"JustDial: location xpath {xp} failed: {e}")
            continue

    if not location_set:
        try:
            driver.add_cookie({
                'name': 'main_city',
                'value': city_clean,
                'domain': '.justdial.com',
                'path': '/'
            })
            print("JustDial: location set via cookie")
        except Exception:
            pass

    # Step B: load the search URL
    city_slug = city_clean.replace(' ', '-')
    search_url = f"https://www.justdial.com/{city_slug}/{kw_slug}"
    print(f"JustDial Phase 1: loading {search_url}")
    driver.get(search_url)

    # Step C: wait for cards to render
    time.sleep(5)

    print(f"JustDial: page title = '{driver.title}'")
    print(f"JustDial: URL = {driver.current_url}")

    # Step D: diagnostic screenshot
    try:
        driver.save_screenshot('jd_phase1_debug.png')
        print("JustDial: screenshot saved")
    except Exception:
        pass

    # Step E: wait for _BZDET links
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((
                By.XPATH,
                "//a[contains(@href,'_BZDET')]"
            ))
        )
        print("JustDial: listing cards found!")
    except TimeoutException:
        print("JustDial: still no _BZDET links after 15s")
        all_links = driver.find_elements(By.TAG_NAME, 'a')
        print(f"JustDial: total links on page: {len(all_links)}")
        if all_links:
            sample = [
                a.get_attribute('href')
                for a in all_links[:10]
                if a.get_attribute('href')
            ]
            print(f"JustDial: sample links: {sample}")

    found = set()
    no_new = 0
    MAX_NO_NEW = 6
    page_num = 1
    start = time.time()
    MAX_TIME = 120

    while (
        len(found) < total
        and (time.time() - start) < MAX_TIME
        and no_new < MAX_NO_NEW
    ):
        # Find all _BZDET profile links on current page
        cards = driver.find_elements(
            By.XPATH, "//a[contains(@href,'_BZDET')]"
        )
        before = len(found)
        for c in cards:
            href = c.get_attribute('href')
            if href:
                found.add(href.split('?')[0])
        after = len(found)

        if after > before:
            print(f"JustDial Phase 1: {after} URLs collected "
                  f"(page {page_num})")
            no_new = 0
            progress_callback(
                25 + min(int((after / max(total, 1)) * 20), 20),
                "Finding businesses",
                after
            )
        else:
            no_new += 1
            print(f"JustDial Phase 1: no new URLs "
                  f"(attempt {no_new}/{MAX_NO_NEW})")

        # Try clicking Next page
        clicked_next = False
        try:
            next_candidates = driver.find_elements(
                By.XPATH,
                "//a[contains(@rel,'next') or "
                "contains(translate(text(),'NEXT','next'),'next') or "
                "contains(@class,'next')]"
            )
            for el in next_candidates:
                try:
                    if el.is_displayed():
                        try:
                            el.click()
                        except Exception:
                            driver.execute_script(
                                'arguments[0].click();', el
                            )
                        page_num += 1
                        time.sleep(4)
                        clicked_next = True
                        break
                except Exception:
                    continue
        except Exception:
            pass

        if not clicked_next:
            # Scroll to load more via lazy loading
            driver.execute_script(
                'window.scrollTo(0, document.body.scrollHeight);'
            )
            time.sleep(2)

    # Final collection pass
    cards = driver.find_elements(
        By.XPATH, "//a[contains(@href,'_BZDET')]"
    )
    for c in cards:
        href = c.get_attribute('href')
        if href:
            found.add(href.split('?')[0])

    result = list(found)[:total]
    print(f"JustDial Phase 1: done - {len(result)} URLs collected")
    return result


def _extract_from_jsonld(html: str) -> dict:
    """
    Extract JSON-LD structured data from page.
    JustDial embeds full business data as JSON-LD on every profile page.
    This is more reliable than CSS selectors which change frequently.
    """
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
    """Regex fallback — find Indian phone numbers in raw HTML."""
    phones = set(re.findall(
        r'\+91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9]\d{9})(?!\d)',
        html
    ))
    return ', '.join(phones)


def _dismiss_popups(driver) -> None:
    """Dismiss JustDial login/modal overlays (pipeline enrichment compatibility)."""
    try:
        driver.execute_script(
            "var p=document.getElementById('loginPop'); if(p) p.remove();"
        )
    except Exception:
        pass
    for xp in (
        "//button[contains(@class,'close')]",
        "//*[@id='loginPop']//button[contains(@class,'close')]",
        "//button[contains(text(),'Skip')]",
    ):
        try:
            for el in driver.find_elements(By.XPATH, xp):
                if el.is_displayed():
                    driver.execute_script('arguments[0].click();', el)
                    time.sleep(0.3)
        except Exception:
            continue


def _scrape_current_profile_page(driver, source_url: str) -> dict:
    """Parse the already-loaded JustDial profile page (pipeline compatibility)."""
    result = {
        'name': '',
        'phone': '',
        'address': '',
        'city': '',
        'website': '',
        'source_url': source_url,
    }

    try:
        html = driver.page_source or ''
        if len(html) < 1000:
            return result

        jld = _extract_from_jsonld(html)
        if jld:
            result['name'] = jld.get('name', '') or ''
            result['phone'] = jld.get('telephone', '') or ''
            adr = jld.get('address') or {}
            if isinstance(adr, dict):
                street = adr.get('streetAddress', '')
                locality = adr.get('addressLocality', '')
                result['city'] = adr.get('addressRegion', '')
                result['address'] = ', '.join(
                    [p for p in [street, locality] if p]
                )
            result['website'] = jld.get('url', '') or ''

        generic_names = {'justdial', 'just dial', 'jd'}

        def is_generic(n):
            return not n or n.strip().lower() in generic_names

        if is_generic(result['name']):
            try:
                result['name'] = driver.find_element(By.TAG_NAME, 'h1').text.strip()
            except Exception:
                pass

        if is_generic(result['name']):
            try:
                title = driver.title or ''
                candidate = re.split(r'[-|:—]', title)[0].strip()
                candidate = re.sub(
                    r'\bJustdial\b', '', candidate, flags=re.I
                ).strip(' -|,')
                if candidate and not is_generic(candidate):
                    result['name'] = candidate
            except Exception:
                pass

        if not result['phone']:
            try:
                tel = driver.find_element(By.CSS_SELECTOR, 'a[href^="tel:"]')
                result['phone'] = (
                    tel.get_attribute('href').replace('tel:', '').strip()
                )
            except Exception:
                result['phone'] = _extract_phone_from_html(html)

        if not result['address']:
            try:
                result['address'] = driver.find_element(
                    By.TAG_NAME, 'address'
                ).text.strip()
            except Exception:
                pass

        if result['website'] and 'justdial.com' in result['website'].lower():
            result['website'] = ''

    except Exception as e:
        print(f'JustDial profile parse error: {e}')

    return result


def _scrape_profile(driver, url: str) -> dict:
    """
    Phase 2: Visit one business profile URL and extract all data.
    Primary method: JSON-LD structured data (most reliable).
    Fallbacks: H1, title tag, tel: links, regex.
    """
    try:
        driver.get(url)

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

        _dismiss_popups(driver)
        result = _scrape_current_profile_page(driver, url)

        print(
            f"JustDial Phase 2: '{result['name']}' | "
            f"phone: {result['phone'] or 'none'} | "
            f"addr: {result['address'][:40] if result['address'] else 'none'}"
        )
        return result

    except WebDriverException as e:
        print(f"JustDial profile WebDriver error {url}: {e}")
    except Exception as e:
        print(f"JustDial profile error {url}: {e}")

    return {
        'name': '',
        'phone': '',
        'address': '',
        'city': '',
        'website': '',
        'source_url': url,
    }


class JustDialEngine(BaseScraperEngine):

    SOURCE_ID = "justdial"
    DISPLAY_NAME = "JustDial"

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
            progress_callback(15, "Setting up search", 0)
            profile_urls = _collect_profile_urls(
                driver, location, keyword,
                total, progress_callback
            )

            if not profile_urls:
                print("JustDial: no profile URLs found in Phase 1")
                progress_callback(100, "Completed", 0)
                return []

            print(f"JustDial: {len(profile_urls)} URLs -> starting Phase 2")
            progress_callback(45, "Extracting contact data", 0)

            # Phase 2 — scrape each profile
            for i, url in enumerate(profile_urls):
                try:
                    data = _scrape_profile(driver, url)

                    # Skip if no name or duplicate
                    key = (
                        (data['name'] or '').strip().lower(),
                        (data['phone'] or '').strip()
                    )
                    if not data['name'] or key in seen:
                        continue
                    seen.add(key)

                    # Build domain from website
                    domain = None
                    if data['website']:
                        domain = (
                            data['website']
                            .replace('https://', '')
                            .replace('http://', '')
                            .replace('www.', '')
                            .split('/')[0]
                        )

                    lead = LeadResult(
                        name=data['name'],
                        address=data['address'] or None,
                        phone_number=data['phone'] or None,
                        website=data['website'] or None,
                        domain=domain,
                        category=keyword,
                        location=location,
                        reviews_count=None,
                        reviews_average=None,
                        latitude=None,
                        longitude=None,
                        source="justdial",
                        source_url=url,
                    )
                    results.append(lead)

                    # Stream lead to frontend immediately
                    if lead_callback:
                        try:
                            lead_callback(lead)
                        except Exception as e:
                            print(f"lead_callback error: {e}")

                    # Update progress
                    pct = 45 + int(
                        (i / len(profile_urls)) * 45
                    )
                    progress_callback(
                        min(pct, 89),
                        "Extracting contact data",
                        len(results)
                    )

                    time.sleep(0.5)

                except Exception as e:
                    print(f"JustDial Phase 2 error for {url}: {e}")
                    continue

        except Exception as e:
            print(f"JustDial engine fatal error: {e}")

        finally:
            if driver is not None:
                try:
                    driver.quit()
                    print("JustDial: browser closed cleanly")
                except Exception:
                    pass

        progress_callback(100, "Completed", len(results))
        print(f"JustDial: finished - {len(results)} leads extracted")
        return results
