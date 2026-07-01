import json
import re
from urllib.parse import urlparse

EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE,
)

PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{2,4}\)?[\s\-]?)?\d{3,4}[\s\-]?\d{3,4}(?:[\s\-]?\d{3,4})?",
)

INDIAN_MOBILE_RE = re.compile(
    r"(?<!\d)(?:\+91[\s\-]?|91[\s\-]?)?[6-9](?:[\s\-]?\d){9}(?!\d)"
)

LINKEDIN_RE = re.compile(
    r"https?://(?:www\.)?linkedin\.com/(?:in|company)/[a-zA-Z0-9_\-/%]+",
    re.IGNORECASE,
)

JSON_LD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)

JUNK_EMAIL_PREFIXES = ("noreply", "no-reply", "donotreply", "mailer-daemon", "postmaster")
GENERIC_EMAIL_PREFIXES = ("info", "contact", "hello", "support", "sales", "admin", "enquiry", "inquiry")
PLACEHOLDER_EMAIL_LOCALS = ("your", "example", "email", "name", "user", "test", "sample")
PLACEHOLDER_EMAIL_DOMAINS = ("example.com", "email.com", "domain.com", "test.com", "yoursite.com")


def _is_placeholder_email(email: str) -> bool:
    local, _, dom = email.lower().partition("@")
    if not dom:
        return True
    if dom in PLACEHOLDER_EMAIL_DOMAINS:
        return True
    if local in PLACEHOLDER_EMAIL_LOCALS:
        return True
    return False


def _normalize_indian_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("91") and len(digits) >= 12:
        digits = digits[-10:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return digits
    return None


def _clean_phone(raw: str) -> str | None:
    indian = _normalize_indian_phone(raw)
    if indian:
        return indian
    digits = re.sub(r"\D", "", raw)
    if len(digits) < 10 or len(digits) > 15:
        return None
    if len(set(digits)) <= 2:
        return None
    return raw.strip()


def extract_emails(text: str) -> list[str]:
    found = []
    for match in EMAIL_RE.findall(text or ""):
        email = match.lower().strip(".")
        local = email.split("@")[0]
        if any(local.startswith(p) for p in JUNK_EMAIL_PREFIXES):
            continue
        if _is_placeholder_email(email):
            continue
        if email not in found:
            found.append(email)
    return found


def extract_phones(text: str) -> list[str]:
    found = []
    blob = text or ""
    for match in INDIAN_MOBILE_RE.findall(blob):
        cleaned = _clean_phone(match)
        if cleaned and cleaned not in found:
            found.append(cleaned)
    for match in PHONE_RE.findall(blob):
        cleaned = _clean_phone(match)
        if cleaned and cleaned not in found:
            found.append(cleaned)
    return found


def _walk_json_ld(node, emails: list[str], phones: list[str], linkedin: list[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            key_lower = key.lower()
            if key_lower == "email" and isinstance(value, str):
                emails.extend(extract_emails(value))
            elif key_lower in ("telephone", "phone") and isinstance(value, str):
                phones.extend(extract_phones(value))
            elif key_lower == "sameas":
                if isinstance(value, str):
                    value = [value]
                if isinstance(value, list):
                    for item in value:
                        if isinstance(item, str) and "linkedin.com" in item.lower():
                            linkedin.extend(extract_linkedin_urls(item))
            elif key_lower == "contactpoint":
                _walk_json_ld(value, emails, phones, linkedin)
            else:
                _walk_json_ld(value, emails, phones, linkedin)
    elif isinstance(node, list):
        for item in node:
            _walk_json_ld(item, emails, phones, linkedin)


def extract_json_ld_contacts(html: str) -> tuple[list[str], list[str], list[str]]:
    emails: list[str] = []
    phones: list[str] = []
    linkedin: list[str] = []
    for match in JSON_LD_RE.finditer(html or ""):
        try:
            data = json.loads(match.group(1))
        except (json.JSONDecodeError, TypeError):
            continue
        _walk_json_ld(data, emails, phones, linkedin)
    return (
        list(dict.fromkeys(emails)),
        list(dict.fromkeys(phones)),
        list(dict.fromkeys(linkedin)),
    )


def extract_linkedin_urls(text: str) -> list[str]:
    found = []
    for match in LINKEDIN_RE.findall(text or ""):
        url = match.split("?")[0].rstrip("/")
        if url not in found:
            found.append(url)
    return found


def pick_best_email(emails: list[str], domain: str | None = None) -> str | None:
    valid = [e for e in emails if not _is_placeholder_email(e)]
    if not valid:
        return None
    if domain:
        domain = domain.lower().removeprefix("www.")
        on_domain = [e for e in valid if e.split("@")[-1].endswith(domain)]
        if on_domain:
            personal = [e for e in on_domain if e.split("@")[0] not in GENERIC_EMAIL_PREFIXES]
            return personal[0] if personal else on_domain[0]
    personal = [e for e in valid if e.split("@")[0] not in GENERIC_EMAIL_PREFIXES]
    return personal[0] if personal else valid[0]


def classify_status(email: str | None, phone: str | None) -> str:
    if not email and not phone:
        return "no_contact"
    if email and email.split("@")[0] in GENERIC_EMAIL_PREFIXES and not phone:
        return "partial"
    return "enriched"


def domain_from_url(url: str) -> str:
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = (parsed.netloc or parsed.path).lower()
    return host.removeprefix("www.")
