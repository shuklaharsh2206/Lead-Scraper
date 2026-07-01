from scraper.base import LeadResult

_SKIP_WEBSITE_DOMAINS = (
    "sulekha.com", "google.com", "instagram.com", "facebook.com",
    "twitter.com", "x.com", "youtube.com", "linkedin.com", "justdial.com",
    "capshine.com",
)


def has_phone_number(lead: LeadResult) -> bool:
    """True only when the lead has a callable phone number."""
    return bool((lead.phone_number or "").strip())


def has_website(lead: LeadResult) -> bool:
    return bool((lead.website or "").strip() or (lead.domain or "").strip())


def has_phone_or_website(lead: LeadResult) -> bool:
    return has_phone_number(lead) or has_website(lead)


def should_save_lead(lead: LeadResult, source_id: str) -> bool:
    """All sources require a phone number to save a lead."""
    return has_phone_number(lead)


def has_contact_details(lead: LeadResult) -> bool:
    """Alias for phone-only contact requirement."""
    return has_phone_number(lead)


def is_business_website(url: str) -> bool:
    lower = (url or "").lower()
    return bool(lower.startswith("http")) and not any(d in lower for d in _SKIP_WEBSITE_DOMAINS)


def compute_stats(leads: list) -> dict:
    total = len(leads)
    with_phone = sum(1 for l in leads if l.phone_number)
    with_website = sum(1 for l in leads if l.website)
    ratings = [l.reviews_average for l in leads if l.reviews_average]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
    return {
        "total": total,
        "with_phone": with_phone,
        "with_website": with_website,
        "avg_rating": avg_rating,
    }
