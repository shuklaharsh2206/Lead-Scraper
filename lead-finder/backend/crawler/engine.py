import re
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from crawler.extractors import (
    classify_status,
    domain_from_url,
    extract_emails,
    extract_json_ld_contacts,
    extract_linkedin_urls,
    extract_phones,
    pick_best_email,
)
from scraper.browser import chrome_session
from services.progress_service import interruptible_sleep

DEFAULT_PATHS = {
    "contact": ["/contact", "/contact-us", "/contactus", "/get-in-touch"],
    "about": ["/about", "/about-us", "/aboutus", "/who-we-are"],
    "team": ["/team", "/our-team", "/leadership", "/management"],
    "careers": ["/careers", "/jobs", "/work-with-us"],
    "privacy": ["/privacy", "/privacy-policy"],
}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


@dataclass
class PageContact:
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    linkedin_urls: list[str] = field(default_factory=list)
    company_name: str | None = None
    source_page: str | None = None


@dataclass
class SiteCrawlResult:
    domain: str
    company_name: str | None = None
    contact_name: str | None = None
    role: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    source_page: str | None = None
    status: str = "no_contact"
    pages_scanned: int = 0


def normalize_seed(url: str) -> str:
    raw = url.strip()
    if not raw:
        return ""
    if not raw.startswith(("http://", "https://")):
        raw = f"https://{raw}"
    parsed = urlparse(raw)
    if not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}"


class WebCrawler:
    def __init__(
        self,
        seeds: list[str],
        max_pages_per_site: int = 10,
        max_depth: int = 2,
        timeout_sec: int = 15,
        priority_paths: list[str] | None = None,
        require_contact: bool = True,
        browser_fallback: bool = True,
        progress_callback: Callable[[int, str, int], None] | None = None,
        result_callback: Callable[[SiteCrawlResult], None] | None = None,
    ):
        self.seeds = [normalize_seed(s) for s in seeds if normalize_seed(s)]
        self.seeds = list(dict.fromkeys(self.seeds))
        self.max_pages_per_site = max_pages_per_site
        self.max_depth = max_depth
        self.timeout_sec = timeout_sec
        self.priority_paths = priority_paths or ["contact", "about", "team"]
        self.require_contact = require_contact
        self.browser_fallback = browser_fallback
        self.progress_callback = progress_callback
        self.result_callback = result_callback
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": USER_AGENT})
        self._last_pct = 0
        self._last_status = ""
        self._last_found = 0

    def run(self) -> list[SiteCrawlResult]:
        results: list[SiteCrawlResult] = []
        total = len(self.seeds)
        found = 0

        for idx, base_url in enumerate(self.seeds):
            self._check_cancel()
            domain = domain_from_url(base_url)
            pct = int((idx / max(total, 1)) * 95)
            self._report(pct, f"Crawling {domain}…", found)

            try:
                site_result = self._crawl_site(base_url)
            except Exception as exc:
                site_result = SiteCrawlResult(domain=domain, status="no_contact")
                self._report(pct, f"Error on {domain}: {exc}", found)
                continue

            if self.require_contact and site_result.status == "no_contact":
                continue

            results.append(site_result)
            found += 1
            if self.result_callback:
                self.result_callback(site_result)

            pct = int(((idx + 1) / max(total, 1)) * 95)
            self._report(pct, f"Finished {domain}", found)

        self._report(100, "Crawl complete", found)
        return results

    def _report(self, percent: int, status: str, found: int) -> None:
        self._last_pct = percent
        self._last_status = status
        self._last_found = found
        if self.progress_callback:
            self.progress_callback(percent, status, found)

    def _check_cancel(self) -> None:
        if self.progress_callback:
            self.progress_callback(self._last_pct, self._last_status, self._last_found)

    def _fetch(self, url: str) -> str | None:
        try:
            resp = self._session.get(url, timeout=self.timeout_sec, allow_redirects=True)
            if resp.status_code >= 400:
                return None
            content_type = resp.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                return None
            return resp.text
        except requests.RequestException:
            return None

    def _crawl_site(self, base_url: str) -> SiteCrawlResult:
        domain = domain_from_url(base_url)
        all_emails: list[str] = []
        all_phones: list[str] = []
        all_linkedin: list[str] = []
        company_name: str | None = None
        best_source: str | None = None
        pages_scanned = 0

        queue: list[tuple[str, int]] = []
        seen: set[str] = set()

        for key in self.priority_paths:
            for path in DEFAULT_PATHS.get(key, []):
                queue.append((urljoin(base_url, path), 0))

        queue.append((base_url, 0))

        while queue and pages_scanned < self.max_pages_per_site:
            self._check_cancel()
            url, depth = queue.pop(0)
            norm = url.rstrip("/")
            if norm in seen:
                continue
            seen.add(norm)

            html = self._fetch(url)
            if not html:
                continue

            pages_scanned += 1
            contact = self._parse_page(html, url)
            if contact.company_name and not company_name:
                company_name = contact.company_name
            if contact.emails:
                all_emails.extend(contact.emails)
                best_source = best_source or contact.source_page
            if contact.phones:
                all_phones.extend(contact.phones)
                best_source = best_source or contact.source_page
            if contact.linkedin_urls:
                all_linkedin.extend(contact.linkedin_urls)

            if depth < self.max_depth:
                for link in self._internal_links(html, url, domain):
                    if link.rstrip("/") not in seen:
                        queue.append((link, depth + 1))

        if self.browser_fallback and not all_emails:
            self._report(
                self._last_pct,
                f"Loading {domain} in Chrome for email…",
                self._last_found,
            )
            self._browser_enrich(
                base_url,
                all_emails,
                all_phones,
                all_linkedin,
                seen,
            )

        email = pick_best_email(list(dict.fromkeys(all_emails)), domain=domain)
        phone = all_phones[0] if all_phones else None
        linkedin = all_linkedin[0] if all_linkedin else None
        status = classify_status(email, phone)

        return SiteCrawlResult(
            domain=domain,
            company_name=company_name,
            email=email,
            phone=phone,
            linkedin_url=linkedin,
            source_page=best_source,
            status=status,
            pages_scanned=pages_scanned,
        )

    def _browser_enrich(
        self,
        base_url: str,
        all_emails: list[str],
        all_phones: list[str],
        all_linkedin: list[str],
        seen: set[str],
    ) -> None:
        """Load JS-rendered pages in Chrome when static HTML has no email."""
        render_urls: list[str] = [base_url]
        for key in self.priority_paths:
            for path in DEFAULT_PATHS.get(key, [])[:2]:
                render_urls.append(urljoin(base_url, path))
        render_urls = list(dict.fromkeys(render_urls))[:4]

        try:
            with chrome_session(interactive=True) as driver:
                for url in render_urls:
                    self._check_cancel()
                    norm = url.rstrip("/")
                    if norm in seen:
                        continue
                    try:
                        driver.set_page_load_timeout(self.timeout_sec)
                        driver.get(url)
                        interruptible_sleep(3)
                        html = driver.page_source or ""
                    except Exception:
                        continue
                    if not html:
                        continue
                    seen.add(norm)
                    contact = self._parse_page(html, url)
                    if contact.emails:
                        all_emails.extend(contact.emails)
                    if contact.phones:
                        all_phones.extend(contact.phones)
                    if contact.linkedin_urls:
                        all_linkedin.extend(contact.linkedin_urls)
                    if all_emails:
                        break
        except Exception:
            pass

    def _parse_page(self, html: str, page_url: str) -> PageContact:
        soup = BeautifulSoup(html, "html.parser")

        script_blob = " ".join(
            tag.string for tag in soup.find_all("script") if tag.string
        )
        ld_emails, ld_phones, ld_linkedin = extract_json_ld_contacts(html)

        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        text = soup.get_text(" ", strip=True)
        hrefs = " ".join(a.get("href", "") for a in soup.find_all("a", href=True))
        blob = f"{text} {hrefs} {script_blob}"

        emails = extract_emails(blob)
        emails.extend(ld_emails)
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("mailto:"):
                emails.extend(extract_emails(href.replace("mailto:", "")))

        phones = extract_phones(blob)
        phones.extend(ld_phones)
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("tel:"):
                phones.extend(extract_phones(href.replace("tel:", "")))

        linkedin = extract_linkedin_urls(hrefs)
        linkedin.extend(ld_linkedin)

        title = soup.title.string.strip() if soup.title and soup.title.string else None
        h1 = soup.find("h1")
        company = None
        if h1 and h1.get_text(strip=True):
            company = h1.get_text(strip=True)[:120]
        elif title:
            company = re.sub(r"\s*[\|\-–].*$", "", title).strip()[:120]

        return PageContact(
            emails=list(dict.fromkeys(emails)),
            phones=list(dict.fromkeys(phones)),
            linkedin_urls=linkedin,
            company_name=company,
            source_page=page_url,
        )

    def _internal_links(self, html: str, page_url: str, domain: str) -> list[str]:
        soup = BeautifulSoup(html, "html.parser")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            full = urljoin(page_url, href)
            parsed = urlparse(full)
            link_domain = domain_from_url(full)
            if link_domain != domain:
                continue
            clean = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            links.append(clean)
        return links
