"""Decision-maker designation filter for Phase 2b."""

DECISION_MAKER_TERMS = (
    "owner",
    "founder",
    "co-founder",
    "cofounder",
    "director",
    "managing director",
    " md",
    "md ",
    "ceo",
    "cto",
    "coo",
    "proprietor",
    "partner",
    "chief executive",
    "chairman",
    "chairperson",
)

HARD_EXCLUDE_TERMS = (
    "receptionist",
    "assistant",
    "intern",
    "trainee",
    "secretary",
    "coordinator",
    "associate",
)


def is_decision_maker(designation: str | None, headline: str | None = None) -> bool:
    text = f"{designation or ''} {headline or ''}".strip().lower()
    if not text:
        return False
    if any(term in text for term in HARD_EXCLUDE_TERMS):
        return False
    if "manager" in text and "managing director" not in text:
        return False
    if "executive" in text:
        if not any(x in text for x in ("chief executive", "executive director", "managing director")):
            return False
    return any(term in text for term in DECISION_MAKER_TERMS)
