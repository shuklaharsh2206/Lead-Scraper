import uuid

from sqlalchemy.orm import Session

from db.database import SessionLocal
from db.models import Search, Lead
from scraper.base import LeadResult
from scraper.registry import get_engine
from scraper.browser import bind_job_browser, unbind_job_browser, cleanup_job_browser
from services.progress_service import update_progress, push_lead, check_cancelled, JobCancelled, is_cancelled
from services.data_processor import should_save_lead


def _count_saved_leads(search_id: str) -> int:
    db = SessionLocal()
    try:
        return db.query(Lead).filter(Lead.search_id == search_id).count()
    finally:
        db.close()


def run_search(
    search_id: str,
    source_id: str,
    keyword: str,
    location: str,
    total: int,
    radius: str | None,
    db: Session,
    lat: float | None = None,
    lng: float | None = None,
) -> None:
    engine = get_engine(source_id)

    db.query(Search).filter(Search.id == search_id).update({"status": "running"})
    db.commit()

    def progress_callback(percent: int, status: str, found: int) -> None:
        check_cancelled(search_id)
        update_progress(search_id, percent, status, found)

    def lead_callback(lead_result: LeadResult) -> None:
        check_cancelled(search_id)
        if not should_save_lead(lead_result, source_id):
            return
        # Each lead gets its own short-lived DB session — safe to call from scraper thread
        lead_db = SessionLocal()
        try:
            lead_id = str(uuid.uuid4())
            lead = Lead(
                id=lead_id,
                search_id=search_id,
                source=lead_result.source,
                source_url=lead_result.source_url,
                name=lead_result.name,
                address=lead_result.address,
                phone_number=lead_result.phone_number,
                website=lead_result.website,
                domain=lead_result.domain,
                category=lead_result.category,
                location=lead_result.location,
                reviews_count=lead_result.reviews_count,
                reviews_average=lead_result.reviews_average,
                latitude=lead_result.latitude,
                longitude=lead_result.longitude,
            )
            lead_db.add(lead)
            lead_db.commit()

            # Push to SSE queue so stream can emit it immediately
            push_lead(search_id, {
                "id": lead_id,
                "name": lead_result.name,
                "address": lead_result.address,
                "phone_number": lead_result.phone_number,
                "website": lead_result.website,
                "domain": lead_result.domain,
                "category": lead_result.category,
                "location": lead_result.location,
                "reviews_count": lead_result.reviews_count,
                "reviews_average": lead_result.reviews_average,
                "latitude": lead_result.latitude,
                "longitude": lead_result.longitude,
                "source": lead_result.source,
                "source_url": lead_result.source_url,
            })
        except Exception:
            lead_db.rollback()
        finally:
            lead_db.close()

    bind_job_browser(search_id)
    try:
        leads = engine.run(
            keyword, location, total, progress_callback, lead_callback,
            radius=radius, lat=lat, lng=lng,
        )

        # Leads already saved individually by lead_callback.
        # Just mark search as completed with final count.
        db.query(Search).filter(Search.id == search_id).update({
            "status": "completed",
            "total_results": len(leads),
        })
        db.commit()

    except JobCancelled:
        found = _count_saved_leads(search_id)
        db.query(Search).filter(Search.id == search_id).update({
            "status": "cancelled",
            "total_results": found,
        })
        db.commit()
        update_progress(search_id, 100, "Stopped by user", found)

    except Exception as e:
        if is_cancelled(search_id):
            found = _count_saved_leads(search_id)
            db.query(Search).filter(Search.id == search_id).update({
                "status": "cancelled",
                "total_results": found,
            })
            db.commit()
            update_progress(search_id, 100, "Stopped by user", found)
        else:
            db.query(Search).filter(Search.id == search_id).update({"status": "failed"})
            db.commit()
            msg = str(e).strip() or type(e).__name__
            msg = msg.encode("ascii", "replace").decode("ascii")
            update_progress(search_id, 100, f"Failed: {msg}", 0)
    finally:
        cleanup_job_browser(search_id)
        unbind_job_browser()
