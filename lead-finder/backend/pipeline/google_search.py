import re

from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pipeline.designations import is_decision_maker
from pipeline.linkedin_profile import _split_headline
from crawler.extractors import extract_emails, extract_phones, pick_best_email
from services.progress_service import abort_if_cancelled, interruptible_sleep

_LINKEDIN_IN_RE = re.compile(
    r"https?://(?:[a-z]{2,3}\.)?linkedin\.com/in/[a-zA-Z0-9\-_%]+/?",
    re.I,
)

_SKIP_PATHS = ("/company/", "/jobs/", "/posts/", "/pulse/", "/school/", "/groups/")

_DM_QUERY_TERMS = "Owner OR Founder OR Director OR CEO OR MD OR Proprietor OR Partner"

_KEYWORD_TYPO_FIXES = (
    ("designe", "designer"),
    ("desinger", "designer"),
    ("interrior", "interior"),
    ("architec", "architect"),
)


def normalize_keyword(keyword: str) -> str:
    """Fix common typos so Google returns better results."""
    text = keyword.strip()
    if not text:
        return text
    for typo, fix in _KEYWORD_TYPO_FIXES:
        text = re.sub(rf"\b{re.escape(typo)}\b", fix, text, flags=re.I)
    return text


def build_linkedin_query(keyword: str, location: str) -> str:
    keyword = normalize_keyword(keyword)
    return f'site:linkedin.com/in/ "{keyword.strip()}" "{location.strip()}"'


def build_decision_maker_query(keyword: str, location: str) -> str:
    """Fallback query when the default search finds few decision makers."""
    keyword = normalize_keyword(keyword)
    return (
        f"site:linkedin.com/in/ ({_DM_QUERY_TERMS}) "
        f'"{keyword.strip()}" "{location.strip()}"'
    )


def _normalize_linkedin_url(url: str) -> str | None:
    clean = url.split("?")[0].split("#")[0].rstrip("/")
    if not _LINKEDIN_IN_RE.match(clean):
        return None
    lower = clean.lower()
    if any(skip in lower for skip in _SKIP_PATHS):
        return None
    return clean


def _name_from_linkedin_slug(url: str) -> str:
    match = re.search(r"linkedin\.com/in/([^/?#]+)", url, re.I)
    if not match:
        return ""
    slug = match.group(1)
    slug = re.sub(r"-[a-f0-9]{6,}$", "", slug, flags=re.I)
    slug = re.sub(r"-?\d+$", "", slug)
    parts = [p for p in slug.split("-") if p and not p.isdigit()]
    if len(parts) < 2:
        return ""
    return " ".join(p.capitalize() for p in parts)


def _parse_serp_title(title: str, url: str, default_location: str) -> dict | None:
    title = re.sub(r"\s+", " ", (title or "").strip())
    if not title or title.lower() == "linkedin":
        return None

    name = ""
    headline = ""
    for sep in (" - ", " | ", " – ", " — "):
        if sep in title:
            name, headline = title.split(sep, 1)
            name = name.strip()
            headline = headline.strip()
            break

    if not headline:
        headline = title
        name = _name_from_linkedin_slug(url)

    if not name:
        name = _name_from_linkedin_slug(url)
    if not name or len(name) < 3:
        return None

    designation, company = _split_headline(headline)
    if not designation:
        designation = headline
    if not _is_likely_company(company):
        company = ""

    return {
        "linkedin_url": url,
        "full_name": name,
        "headline": headline,
        "designation": designation,
        "company": company,
        "location": default_location,
    }


def _extract_profiles_from_serp(driver, default_location: str) -> list[dict]:
    """Parse LinkedIn profile previews from the current Google results page."""
    profiles: list[dict] = []
    seen: set[str] = set()

    rows: list[dict] = []
    try:
        rows = driver.execute_script(
            """
            return Array.from(document.querySelectorAll('h3'))
              .map(h3 => {
                const title = (h3.innerText || '').trim();
                if (!title || title.toLowerCase() === 'linkedin') return null;
                const a = h3.closest('a[href*="linkedin.com/in/"]');
                if (!a) return null;
                const href = (a.href || '').split('?')[0].split('#')[0];
                return {title, href};
              })
              .filter(Boolean);
            """
        ) or []
    except (StaleElementReferenceException, Exception):
        rows = []

    for row in rows:
        title = (row.get("title") or "").strip()
        href = row.get("href") or ""
        norm = _normalize_linkedin_url(href)
        if not norm or norm in seen:
            continue
        seen.add(norm)
        profile = _parse_serp_title(title, norm, default_location)
        if profile:
            profiles.append(profile)

    if profiles:
        return profiles

    html = driver.page_source or ""
    for match in _LINKEDIN_IN_RE.finditer(html):
        norm = _normalize_linkedin_url(match.group(0))
        if not norm or norm in seen:
            continue
        slug_name = _name_from_linkedin_slug(norm)
        if not slug_name:
            continue
        seen.add(norm)
        profile = _parse_serp_title(slug_name, norm, default_location)
        if profile:
            profiles.append(profile)

    return profiles


def _extract_google_result_hrefs(driver) -> list[str]:
    """Collect result links from Google without holding live element references."""
    hrefs: list[str] = []
    try:
        hrefs = driver.execute_script(
            """
            const out = [];
            const seen = new Set();
            for (const a of document.querySelectorAll('a[href^="http"]')) {
              const href = (a.href || '').split('?')[0].split('#')[0];
              if (!href || seen.has(href)) continue;
              seen.add(href);
              out.push(href);
            }
            return out;
            """
        ) or []
    except (StaleElementReferenceException, Exception):
        hrefs = []

    if not hrefs:
        for match in re.finditer(r'href="(https?://[^"]+)"', driver.page_source or ""):
            hrefs.append(match.group(1).split("?")[0].split("#")[0])

    deduped: list[str] = []
    seen: set[str] = set()
    for href in hrefs:
        if href not in seen:
            seen.add(href)
            deduped.append(href)
    return deduped


def _extract_links_from_page(driver) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for href in _extract_google_result_hrefs(driver):
        for match in _LINKEDIN_IN_RE.findall(href):
            norm = _normalize_linkedin_url(match)
            if norm and norm not in seen:
                seen.add(norm)
                found.append(norm)
    for match in _LINKEDIN_IN_RE.findall(driver.page_source or ""):
        norm = _normalize_linkedin_url(match)
        if norm and norm not in seen:
            seen.add(norm)
            found.append(norm)
    return found


def _dismiss_google_consent(driver) -> None:
    try:
        driver.execute_script(
            """
            const labels = ['Accept all', 'Accept All', 'I agree'];
            for (const el of document.querySelectorAll('button, div[role="button"]')) {
              const t = (el.innerText || '').trim();
              if (labels.some(l => t.includes(l))) { el.click(); return true; }
            }
            return false;
            """
        )
        interruptible_sleep(1)
    except (StaleElementReferenceException, Exception):
        pass


def _run_google_query(driver, query: str) -> bool:
    driver.get("https://www.google.com/ncr")
    interruptible_sleep(2)
    _dismiss_google_consent(driver)
    try:
        box = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "q"))
        )
        box.clear()
        box.send_keys(query)
        box.send_keys(Keys.ENTER)
    except TimeoutException:
        return False
    interruptible_sleep(3)
    _dismiss_google_consent(driver)
    return True


def _click_google_next_page(driver) -> bool:
    try:
        clicked = driver.execute_script(
            """
            const next = document.getElementById('pnnext')
              || Array.from(document.querySelectorAll('a')).find(a =>
                   (a.innerText || '').trim() === 'Next'
                   || (a.getAttribute('aria-label') || '').includes('Next'));
            if (next) { next.click(); return true; }
            return false;
            """
        )
        if clicked:
            interruptible_sleep(3)
            return True
    except (StaleElementReferenceException, Exception):
        pass
    return False


def search_linkedin_profiles(
    driver,
    keyword: str,
    location: str,
    max_profiles: int,
) -> list[dict]:
    """
    Phase 1+2: find LinkedIn decision makers via Google search snippets.
    LinkedIn blocks direct profile visits without login, so we parse Google SERP data.
    """
    location = location.strip()
    collected: list[dict] = []
    seen_urls: set[str] = set()
    queries = [build_linkedin_query(keyword, location), build_decision_maker_query(keyword, location)]

    for query in queries:
        if len(collected) >= max_profiles:
            break
        if not _run_google_query(driver, query):
            continue

        for _ in range(5):
            abort_if_cancelled()
            try:
                page_profiles = _extract_profiles_from_serp(driver, location)
            except (StaleElementReferenceException, Exception):
                page_profiles = []

            for profile in page_profiles:
                url = profile["linkedin_url"]
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                if not is_decision_maker(profile.get("designation"), profile.get("headline")):
                    continue
                profile["source_tags"] = ["google", "linkedin"]
                collected.append(profile)
                if len(collected) >= max_profiles:
                    return collected

            if len(collected) >= max_profiles:
                break
            if not _click_google_next_page(driver):
                break

    return collected


def search_linkedin_urls(
    driver,
    keyword: str,
    location: str,
    max_urls: int,
) -> list[str]:
    """Phase 1: Google search for public LinkedIn profile URLs."""
    query = build_linkedin_query(keyword, location)
    collected: list[str] = []
    seen: set[str] = set()

    if not _run_google_query(driver, query):
        return []

    for page in range(5):
        abort_if_cancelled()
        for url in _extract_links_from_page(driver):
            if url not in seen:
                seen.add(url)
                collected.append(url)
            if len(collected) >= max_urls:
                return collected

        if len(collected) >= max_urls:
            break
        if not _click_google_next_page(driver):
            break

    return collected[:max_urls]


def _is_likely_company(name: str) -> bool:
    """Reject headline fragments mistaken for company names."""
    text = (name or "").strip()
    if not text or len(text) < 3:
        return False
    if text in ("...", "…", "-", "|"):
        return False
    lower = text.lower()
    if lower in ("interior designer", "interior designing", "freelance", "self employed"):
        return False
    role_words = ("designer", "architect", "consultant", "freelance", "stylist", "decorator")
    if any(w in lower for w in role_words) and len(text.split()) <= 4:
        return False
    return True


def _extract_organic_links(driver) -> list[str]:
    """Google organic result URLs paired with h3 titles."""
    links: list[str] = []
    try:
        rows = driver.execute_script(
            """
            return Array.from(document.querySelectorAll('h3'))
              .map(h3 => {
                const a = h3.closest('a[href^="http"]');
                if (!a) return null;
                return a.href.split('?')[0].split('#')[0];
              })
              .filter(Boolean);
            """
        ) or []
        seen: set[str] = set()
        for href in rows:
            if href not in seen:
                seen.add(href)
                links.append(href)
    except (StaleElementReferenceException, Exception):
        pass
    return links


def _website_search_queries(
    company: str,
    location: str,
    person_name: str,
    keyword: str,
) -> list[str]:
    queries: list[str] = []
    if company:
        queries.extend([
            f"{company} {location}",
            f'"{company}" {location} contact',
            f'"{company}" "{location}" official website',
        ])
    if person_name and keyword:
        queries.extend([
            f'"{person_name}" {keyword} {location}',
            f'"{person_name}" {keyword} {location} contact',
        ])
    elif person_name:
        queries.append(f'"{person_name}" {location} contact')
    return list(dict.fromkeys(queries))


def _score_website_candidate(href: str, company: str) -> int:
    from urllib.parse import urlparse

    lower = href.lower()
    if "google.com" in lower or "/search" in lower:
        return -100
    hard_skip = (
        "linkedin.", "facebook.", "instagram.", "twitter.", "x.com",
        "youtube.", "wikipedia.", "pinterest.", "zoominfo.",
    )
    if any(d in lower for d in hard_skip):
        return -50

    score = 0
    if "justdial.com" in lower:
        score += 3
    if lower.endswith(".in") or ".in/" in lower:
        score += 4
    if company:
        token = re.sub(r"[^a-z0-9]", "", company.lower())[:12]
        host = re.sub(r"[^a-z0-9]", "", urlparse(href).netloc.lower())
        if token and len(token) >= 4 and token in host:
            score += 10
    if score == 0:
        score = 1
    return score


def _pick_best_website(candidates: list[str], company: str) -> str | None:
    ranked = sorted(
        ((href, _score_website_candidate(href, company)) for href in candidates),
        key=lambda x: x[1],
        reverse=True,
    )
    for href, score in ranked:
        if score > 0:
            return href
    return None


def search_google_contacts(
    driver,
    company: str,
    location: str,
    *,
    person_name: str = "",
    keyword: str = "",
) -> dict:
    """Extract phone/email visible on Google result pages."""
    queries: list[str] = []
    if company:
        queries.append(f'"{company}" {location} contact phone')
    if person_name and keyword:
        queries.append(f'"{person_name}" {keyword} {location} phone email')
    elif person_name:
        queries.append(f'"{person_name}" {location} contact phone')

    emails: list[str] = []
    phones: list[str] = []
    for query in queries[:2]:
        if not _run_google_query(driver, query):
            continue
        try:
            text = driver.find_element(By.TAG_NAME, "body").text
        except Exception:
            text = driver.page_source or ""
        emails.extend(extract_emails(text))
        phones.extend(extract_phones(text))

    email = pick_best_email(list(dict.fromkeys(emails)))
    phone = phones[0] if phones else None
    return {"email": email, "phone": phone}


def find_justdial_url_via_google(
    driver,
    company: str,
    location: str,
    *,
    person_name: str = "",
    keyword: str = "",
) -> str | None:
    term = company or f"{person_name} {keyword}".strip()
    if not term:
        return None
    queries = [
        f'"{term}" {location} site:justdial.com',
        f"{term} {location} justdial phone",
    ]
    for query in queries:
        if not _run_google_query(driver, query):
            continue
        for href in _extract_organic_links(driver):
            if "justdial.com" in href.lower():
                return href
    return None


def search_company_website(
    driver,
    company: str,
    location: str,
    *,
    person_name: str = "",
    keyword: str = "",
) -> str | None:
    """Find a company website or JustDial listing via Google organic results."""
    company = company.strip()
    person_name = person_name.strip()
    keyword = keyword.strip()

    if not _is_likely_company(company):
        company = ""

    queries = _website_search_queries(company, location, person_name, keyword)
    if not queries:
        return None

    for query in queries:
        if not _run_google_query(driver, query):
            continue

        candidates = _extract_organic_links(driver)
        picked = _pick_best_website(candidates, company)
        if picked:
            return picked

    return None
