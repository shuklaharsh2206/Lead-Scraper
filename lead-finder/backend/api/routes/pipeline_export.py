from datetime import date

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import PipelineJob
from services.pipeline_export_service import export_pipeline_to_csv, export_pipeline_to_excel

router = APIRouter()


@router.get("/pipeline-export/{job_id}")
def export_pipeline_results(
    job_id: str,
    format: str = Query("xlsx", regex="^(xlsx|csv)$"),
    db: Session = Depends(get_db),
):
    job = db.query(PipelineJob).filter(PipelineJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Pipeline job not found")
    if job.status not in ("completed", "cancelled"):
        raise HTTPException(status_code=400, detail="Pipeline is not completed yet")

    kw = job.keyword.replace(" ", "_")[:25]
    loc = job.location.replace(" ", "_")[:20]
    date_str = date.today().strftime("%Y-%m-%d")
    filename = f"{kw}_{loc}_{date_str}"

    if format == "xlsx":
        data = export_pipeline_to_excel(job_id, db)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
        )

    data = export_pipeline_to_csv(job_id, db)
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
    )
