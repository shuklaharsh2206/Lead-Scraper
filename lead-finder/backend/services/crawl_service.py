import uuid

from sqlalchemy.orm import Session

from crawler.engine import WebCrawler, SiteCrawlResult, normalize_seed
from db.database import SessionLocal
from db.models import Crawl, CrawlResult, Lead, Search
from scraper.browser import bind_job_browser, unbind_job_browser, cleanup_job_browser
from services.progress_service import push_lead, update_progress, check_cancelled, JobCancelled, is_cancelled


def _count_crawl_results(crawl_id: str) -> int:
    db = SessionLocal()
    try:
        return db.query(CrawlResult).filter(CrawlResult.crawl_id == crawl_id).count()
    finally:
        db.close()


def resolve_seeds_from_search(
    db: Session,
    search_id: str,
    lead_filter: str,
) -> list[str]:
    leads = db.query(Lead).filter(Lead.search_id == search_id).all()
    seeds: list[str] = []
    for lead in leads:
        website = (lead.website or "").strip()
        domain = (lead.domain or "").strip()
        phone = (lead.phone_number or "").strip()

        if lead_filter == "website_only":
            if not website and not domain:
                continue
        elif lead_filter == "website_and_phone":
            if not (website or domain) or not phone:
                continue

        url = website or (f"https://{domain}" if domain else "")
        normalized = normalize_seed(url)
        if normalized:
            seeds.append(normalized)

    return list(dict.fromkeys(seeds))


def run_crawl(
    crawl_id: str,
    seeds: list[str],
    max_pages_per_site: int,
    max_depth: int,
    timeout_sec: int,
    priority_paths: list[str],
    require_contact: bool,
    db: Session,
) -> None:
    db.query(Crawl).filter(Crawl.id == crawl_id).update({
        "status": "running",
        "total_sites": len(seeds),
    })
    db.commit()

    def progress_callback(percent: int, status: str, found: int) -> None:
        check_cancelled(crawl_id)
        update_progress(crawl_id, percent, status, found)

    def result_callback(result: SiteCrawlResult) -> None:
        check_cancelled(crawl_id)
        result_db = SessionLocal()
        try:
            result_id = str(uuid.uuid4())
            row = CrawlResult(
                id=result_id,
                crawl_id=crawl_id,
                domain=result.domain,
                company_name=result.company_name,
                contact_name=result.contact_name,
                role=result.role,
                email=result.email,
                phone=result.phone,
                linkedin_url=result.linkedin_url,
                source_page=result.source_page,
                status=result.status,
                pages_scanned=result.pages_scanned,
            )
            result_db.add(row)
            result_db.commit()

            push_lead(crawl_id, {
                "id": result_id,
                "domain": result.domain,
                "company_name": result.company_name,
                "contact_name": result.contact_name,
                "role": result.role,
                "email": result.email,
                "phone": result.phone,
                "linkedin_url": result.linkedin_url,
                "source_page": result.source_page,
                "status": result.status,
                "pages_scanned": result.pages_scanned,
            })
        except Exception:
            result_db.rollback()
        finally:
            result_db.close()

    try:
        bind_job_browser(crawl_id)
        crawler = WebCrawler(
            seeds=seeds,
            max_pages_per_site=max_pages_per_site,
            max_depth=max_depth,
            timeout_sec=timeout_sec,
            priority_paths=priority_paths,
            require_contact=require_contact,
            progress_callback=progress_callback,
            result_callback=result_callback,
        )
        results = crawler.run()

        db.query(Crawl).filter(Crawl.id == crawl_id).update({
            "status": "completed",
            "total_results": len(results),
        })
        db.commit()
    except JobCancelled:
        found = _count_crawl_results(crawl_id)
        db.query(Crawl).filter(Crawl.id == crawl_id).update({
            "status": "cancelled",
            "total_results": found,
        })
        db.commit()
        update_progress(crawl_id, 100, "Stopped by user", found)
    except Exception as exc:
        if is_cancelled(crawl_id):
            found = _count_crawl_results(crawl_id)
            db.query(Crawl).filter(Crawl.id == crawl_id).update({
                "status": "cancelled",
                "total_results": found,
            })
            db.commit()
            update_progress(crawl_id, 100, "Stopped by user", found)
        else:
            db.query(Crawl).filter(Crawl.id == crawl_id).update({"status": "failed"})
            db.commit()
            update_progress(crawl_id, 100, f"Failed: {exc}", 0)
    finally:
        cleanup_job_browser(crawl_id)
        unbind_job_browser()
