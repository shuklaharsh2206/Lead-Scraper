import uuid
import asyncio
import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.schemas import PipelineRequest, PipelineResponse, PipelineResultsResponse, PipelineLeadOut
from db.database import get_db
from db.models import PipelineJob, PipelineLead
from services.pipeline_service import run_pipeline
from services.progress_service import init_progress, get_progress, wait_for_update, pop_leads, cleanup, request_cancel

router = APIRouter()


@router.post("/pipeline", response_model=PipelineResponse)
async def start_pipeline(
    request: PipelineRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    if not request.keyword.strip():
        raise HTTPException(status_code=422, detail="Keyword cannot be empty")
    if not request.location.strip():
        raise HTTPException(status_code=422, detail="Location cannot be empty")
    if request.total not in (10, 20, 50):
        raise HTTPException(status_code=422, detail="Total must be 10, 20, or 50")

    job_id = str(uuid.uuid4())
    job = PipelineJob(
        id=job_id,
        keyword=request.keyword.strip(),
        location=request.location.strip(),
        total=request.total,
        status="pending",
    )
    db.add(job)
    db.commit()

    init_progress(job_id)

    background_tasks.add_task(
        asyncio.to_thread,
        run_pipeline,
        job_id,
        request.keyword.strip(),
        request.location.strip(),
        request.total,
        db,
    )

    return PipelineResponse(job_id=job_id, status="started")


@router.post("/pipeline/{job_id}/stop")
def stop_pipeline(job_id: str, db: Session = Depends(get_db)):
    job = db.query(PipelineJob).filter(PipelineJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Pipeline job not found")
    if job.status not in ("pending", "running"):
        raise HTTPException(status_code=400, detail="Pipeline is not running")
    if not request_cancel(job_id):
        raise HTTPException(status_code=400, detail="Pipeline is not active")
    return {"job_id": job_id, "status": "stopping"}


@router.get("/pipeline/{job_id}/progress")
async def stream_pipeline_progress(job_id: str):
    async def event_generator():
        while True:
            await wait_for_update(job_id)
            progress = get_progress(job_id)
            if progress is None:
                break
            percent = progress.get("percent", 0)
            yield f"event: progress\ndata: {json.dumps(progress)}\n\n"
            for lead in pop_leads(job_id):
                yield f"event: lead\ndata: {json.dumps(lead)}\n\n"
            if percent >= 100:
                yield f"event: done\ndata: {{}}\n\n"
                cleanup(job_id)
                break

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/pipeline/{job_id}/results", response_model=PipelineResultsResponse)
def get_pipeline_results(job_id: str, db: Session = Depends(get_db)):
    job = db.query(PipelineJob).filter(PipelineJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Pipeline job not found")
    rows = db.query(PipelineLead).filter(PipelineLead.job_id == job_id).all()
    return PipelineResultsResponse(
        job_id=job_id,
        total=len(rows),
        leads=[PipelineLeadOut.model_validate(r) for r in rows],
    )
