import uuid
import asyncio
import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.schemas import (
    CrawlRequest,
    CrawlResponse,
    CrawlResultsResponse,
    CrawlResultOut,
    ExcelParseResponse,
)
from crawler.engine import normalize_seed
from db.database import get_db
from db.models import Crawl, CrawlResult, Search
from services.crawl_service import resolve_seeds_from_search, run_crawl
from services.excel_url_parser import parse_urls_from_excel
from services.progress_service import init_progress, get_progress, wait_for_update, pop_leads, cleanup, request_cancel

router = APIRouter()

ALLOWED_UPLOAD_EXTENSIONS = (".xlsx", ".xls", ".csv")


@router.post("/crawl/parse-excel", response_model=ExcelParseResponse)
async def parse_excel_urls(file: UploadFile = File(...)):
    filename = file.filename or ""
    if not filename.lower().endswith(ALLOWED_UPLOAD_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Upload .xlsx, .xls, or .csv",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        result = parse_urls_from_excel(content, filename)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return ExcelParseResponse(**result)


@router.post("/crawl", response_model=CrawlResponse)
async def start_crawl(
    request: CrawlRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    seeds: list[str] = []

    if request.input_mode == "from_search":
        if not request.source_search_id:
            raise HTTPException(status_code=422, detail="source_search_id is required")
        search = db.query(Search).filter(Search.id == request.source_search_id).first()
        if not search:
            raise HTTPException(status_code=404, detail="Search not found")
        seeds = resolve_seeds_from_search(db, request.source_search_id, request.lead_filter)
    elif request.input_mode in ("paste", "excel"):
        raw_urls = request.urls or []
        seeds = [normalize_seed(u) for u in raw_urls if normalize_seed(u)]
        seeds = list(dict.fromkeys(seeds))
    else:
        raise HTTPException(status_code=422, detail=f"Unknown input_mode: {request.input_mode}")

    if not seeds:
        raise HTTPException(status_code=422, detail="No valid domains or URLs to crawl")

    crawl_id = str(uuid.uuid4())
    crawl = Crawl(
        id=crawl_id,
        input_mode=request.input_mode,
        source_search_id=request.source_search_id,
        status="pending",
        max_pages_per_site=request.max_pages_per_site,
        max_depth=request.max_depth,
        timeout_sec=request.timeout_sec,
        priority_paths=",".join(request.priority_paths),
        require_contact=1 if request.require_contact else 0,
        total_sites=len(seeds),
    )
    db.add(crawl)
    db.commit()

    init_progress(crawl_id)

    background_tasks.add_task(
        asyncio.to_thread,
        run_crawl,
        crawl_id,
        seeds,
        request.max_pages_per_site,
        request.max_depth,
        request.timeout_sec,
        request.priority_paths,
        request.require_contact,
        db,
    )

    return CrawlResponse(crawl_id=crawl_id, status="started", total_sites=len(seeds))


@router.post("/crawl/{crawl_id}/stop")
def stop_crawl(crawl_id: str, db: Session = Depends(get_db)):
    crawl = db.query(Crawl).filter(Crawl.id == crawl_id).first()
    if not crawl:
        raise HTTPException(status_code=404, detail="Crawl not found")
    if crawl.status not in ("pending", "running"):
        raise HTTPException(status_code=400, detail="Crawl is not running")
    if not request_cancel(crawl_id):
        raise HTTPException(status_code=400, detail="Crawl is not active")
    return {"crawl_id": crawl_id, "status": "stopping"}


@router.get("/crawl/{crawl_id}/progress")
async def stream_crawl_progress(crawl_id: str):
    async def event_generator():
        while True:
            await wait_for_update(crawl_id)

            progress = get_progress(crawl_id)
            if progress is None:
                break

            percent = progress.get("percent", 0)
            yield f"event: progress\ndata: {json.dumps(progress)}\n\n"

            for result in pop_leads(crawl_id):
                yield f"event: lead\ndata: {json.dumps(result)}\n\n"

            if percent >= 100:
                yield f"event: done\ndata: {{}}\n\n"
                cleanup(crawl_id)
                break

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/crawl/{crawl_id}/results", response_model=CrawlResultsResponse)
def get_crawl_results(crawl_id: str, db: Session = Depends(get_db)):
    crawl = db.query(Crawl).filter(Crawl.id == crawl_id).first()
    if not crawl:
        raise HTTPException(status_code=404, detail="Crawl not found")

    rows = db.query(CrawlResult).filter(CrawlResult.crawl_id == crawl_id).all()
    return CrawlResultsResponse(
        crawl_id=crawl_id,
        total=len(rows),
        results=[CrawlResultOut.model_validate(r) for r in rows],
    )
