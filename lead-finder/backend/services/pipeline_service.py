import uuid

from sqlalchemy.orm import Session

from db.database import SessionLocal
from db.models import PipelineJob, PipelineLead
from pipeline.engine import DecisionMakerPipeline, PipelineLeadResult
from scraper.browser import bind_job_browser, unbind_job_browser, cleanup_job_browser
from services.progress_service import update_progress, push_lead, check_cancelled, JobCancelled, is_cancelled


def _count_saved_leads(job_id: str) -> int:
    db = SessionLocal()
    try:
        return db.query(PipelineLead).filter(PipelineLead.job_id == job_id).count()
    finally:
        db.close()


def run_pipeline(
    job_id: str,
    keyword: str,
    location: str,
    total: int,
    db: Session,
) -> None:
    db.query(PipelineJob).filter(PipelineJob.id == job_id).update({"status": "running"})
    db.commit()

    def progress_callback(percent: int, status: str, found: int) -> None:
        check_cancelled(job_id)
        update_progress(job_id, percent, status, found)

    def lead_callback(lead: PipelineLeadResult) -> None:
        check_cancelled(job_id)
        lead_db = SessionLocal()
        try:
            lead_id = str(uuid.uuid4())
            row = PipelineLead(
                id=lead_id,
                job_id=job_id,
                full_name=lead.full_name,
                designation=lead.designation,
                company=lead.company,
                location=lead.location,
                linkedin_url=lead.linkedin_url,
                phone=lead.phone,
                email=lead.email,
                website=lead.website,
                quality_score=lead.quality_score,
                source_tags=",".join(lead.source_tags),
            )
            lead_db.add(row)
            lead_db.commit()
            push_lead(job_id, {
                "id": lead_id,
                "full_name": lead.full_name,
                "designation": lead.designation,
                "company": lead.company,
                "location": lead.location,
                "linkedin_url": lead.linkedin_url,
                "phone": lead.phone,
                "email": lead.email,
                "website": lead.website,
                "quality_score": lead.quality_score,
                "source_tags": lead.source_tags,
            })
        except Exception:
            lead_db.rollback()
        finally:
            lead_db.close()

    bind_job_browser(job_id)
    try:
        engine = DecisionMakerPipeline()
        leads = engine.run(keyword, location, total, progress_callback, lead_callback)

        db.query(PipelineJob).filter(PipelineJob.id == job_id).update({
            "status": "completed",
            "total_results": len(leads),
        })
        db.commit()

    except JobCancelled:
        found = _count_saved_leads(job_id)
        db.query(PipelineJob).filter(PipelineJob.id == job_id).update({
            "status": "cancelled",
            "total_results": found,
        })
        db.commit()
        update_progress(job_id, 100, "Stopped by user", found)

    except Exception as e:
        if is_cancelled(job_id):
            found = _count_saved_leads(job_id)
            db.query(PipelineJob).filter(PipelineJob.id == job_id).update({
                "status": "cancelled",
                "total_results": found,
            })
            db.commit()
            update_progress(job_id, 100, "Stopped by user", found)
        else:
            found = _count_saved_leads(job_id)
            if found > 0:
                db.query(PipelineJob).filter(PipelineJob.id == job_id).update({
                    "status": "completed",
                    "total_results": found,
                })
                db.commit()
                update_progress(
                    job_id,
                    100,
                    f"Completed with {found} leads (some profiles skipped due to browser error)",
                    found,
                )
            else:
                db.query(PipelineJob).filter(PipelineJob.id == job_id).update({"status": "failed"})
                db.commit()
                msg = str(e).strip() or type(e).__name__
                msg = msg.encode("ascii", "replace").decode("ascii")
                update_progress(job_id, 100, f"Failed: {msg}", 0)
    finally:
        cleanup_job_browser(job_id)
        unbind_job_browser()
