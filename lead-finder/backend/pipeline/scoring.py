def compute_quality_score(
    *,
    has_name: bool,
    has_company: bool,
    has_location: bool,
    has_designation: bool,
    has_linkedin: bool,
    has_email: bool,
    has_phone: bool,
    has_website: bool,
) -> int:
    score = 0
    if has_name and has_company and has_location:
        score += 25
    if has_linkedin:
        score += 20
    if has_designation:
        score += 15
    if has_email:
        score += 15
    if has_phone:
        score += 10
    if has_website:
        score += 10
    if has_email and has_phone:
        score += 5
    return min(score, 100)
