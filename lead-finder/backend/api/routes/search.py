import uuid
import asyncio
import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Search
from api.schemas import SearchRequest, SearchResponse
from scraper.registry import get_engine
from services.progress_service import init_progress, get_progress, wait_for_update, pop_leads, cleanup, request_cancel
from services.search_service import run_search

router = APIRouter()


@router.post("/search", response_model=SearchResponse)
async def start_search(
    request: SearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    try:
        engine = get_engine(request.source_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown source: {request.source_id}")

    valid, msg = engine.validate_inputs(request.keyword, request.location)
    if not valid:
        raise HTTPException(status_code=422, detail=msg)

    search_id = str(uuid.uuid4())

    search = Search(
        id=search_id,
        source_id=request.source_id,
        keyword=request.keyword,
        location=request.location,
        radius=request.radius,
        status="pending",
    )
    db.add(search)
    db.commit()

    init_progress(search_id)

    background_tasks.add_task(
        asyncio.to_thread,
        run_search,
        search_id,
        request.source_id,
        request.keyword,
        request.location,
        request.total,
        request.radius,
        db,
        request.lat,
        request.lng,
    )

    return SearchResponse(search_id=search_id, status="started")


@router.post("/search/{search_id}/stop")
def stop_search(search_id: str, db: Session = Depends(get_db)):
    search = db.query(Search).filter(Search.id == search_id).first()
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")
    if search.status not in ("pending", "running"):
        raise HTTPException(status_code=400, detail="Search is not running")
    if not request_cancel(search_id):
        raise HTTPException(status_code=400, detail="Search is not active")
    return {"search_id": search_id, "status": "stopping"}


@router.get("/search/{search_id}/progress")
async def stream_progress(search_id: str):
    async def event_generator():
        while True:
            await wait_for_update(search_id)

            progress = get_progress(search_id)
            if progress is None:
                break

            percent = progress.get("percent", 0)

            # Named progress event
            yield f"event: progress\ndata: {json.dumps(progress)}\n\n"

            # Emit any leads that arrived since last tick
            for lead in pop_leads(search_id):
                yield f"event: lead\ndata: {json.dumps(lead)}\n\n"

            if percent >= 100:
                yield f"event: done\ndata: {{}}\n\n"
                cleanup(search_id)
                break

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
