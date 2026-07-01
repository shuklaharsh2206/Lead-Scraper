from dataclasses import dataclass, field

from pipeline.contact_enrichment import enrich_profile_contacts
from pipeline.google_search import (
    normalize_keyword,
    search_linkedin_profiles,
)
from pipeline.scoring import compute_quality_score
from scraper.browser import chrome_session
from services.progress_service import JobCancelled, abort_if_cancelled, interruptible_sleep


@dataclass
class PipelineLeadResult:
    full_name: str
    designation: str = ""
    company: str = ""
    location: str = ""
    linkedin_url: str = ""
    phone: str | None = None
    email: str | None = None
    website: str | None = None
    quality_score: int = 0
    source_tags: list[str] = field(default_factory=list)


class DecisionMakerPipeline:
    def run(
        self,
        keyword: str,
        location: str,
        total: int,
        progress_callback,
        lead_callback=None,
    ) -> list[PipelineLeadResult]:
        keyword = normalize_keyword(keyword.strip())
        location = location.strip()
        results: list[PipelineLeadResult] = []

        with chrome_session(interactive=True) as driver:
            # --- Phase 1 + 2 + 2b (Google SERP; LinkedIn login wall blocks direct visits) ---
            progress_callback(5, "Phase 1: Finding LinkedIn profiles via Google...", 0)
            candidates = search_linkedin_profiles(driver, keyword, location, total * 3)
            if not candidates:
                progress_callback(
                    100,
                    "No decision makers found. Try broader keyword or different location.",
                    0,
                )
                return []

            progress_callback(
                55,
                f"Phase 2: {len(candidates)} decision makers matched filter",
                0,
            )

            # --- Phase 5 ---
            for idx, profile in enumerate(candidates):
                if len(results) >= total:
                    break
                abort_if_cancelled()

                progress_callback(
                    55 + int((idx / max(len(candidates), 1)) * 35),
                    f"Phase 5: Finding contact details... {idx + 1}/{min(len(candidates), total)}",
                    len(results),
                )

                email = None
                phone = None
                website = None
                tags = list(profile.get("source_tags") or ["linkedin"])

                company = profile.get("company") or ""
                try:
                    contacts = enrich_profile_contacts(
                        driver, profile, keyword, location
                    )
                    website = contacts.get("website")
                    email = contacts.get("email")
                    phone = contacts.get("phone")
                    for tag in contacts.get("source_tags") or []:
                        if tag not in tags:
                            tags.append(tag)
                except Exception:
                    continue

                if not email and not phone:
                    continue

                score = compute_quality_score(
                    has_name=bool(profile.get("full_name")),
                    has_company=bool(company),
                    has_location=bool(profile.get("location")),
                    has_designation=bool(profile.get("designation")),
                    has_linkedin=True,
                    has_email=bool(email),
                    has_phone=bool(phone),
                    has_website=bool(website),
                )

                lead = PipelineLeadResult(
                    full_name=profile.get("full_name") or "",
                    designation=profile.get("designation") or "",
                    company=company,
                    location=profile.get("location") or location,
                    linkedin_url=profile.get("linkedin_url") or "",
                    phone=phone,
                    email=email,
                    website=website,
                    quality_score=score,
                    source_tags=tags,
                )
                results.append(lead)
                if lead_callback:
                    lead_callback(lead)

            if not results and candidates:
                progress_callback(
                    100,
                    f"Found {len(candidates)} decision makers but none had phone/email on websites.",
                    0,
                )
            else:
                progress_callback(95, "Finalizing results", len(results))
                progress_callback(100, "Completed", len(results))
        return results
