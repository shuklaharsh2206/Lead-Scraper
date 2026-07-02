from datetime import date

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Crawl
from services.crawl_export_service import export_crawl_to_csv, export_crawl_to_excel

router = APIRouter()


@router.get("/crawl-export/{crawl_id}")
def export_crawl_results(
    crawl_id: str,
    format: str = Query("xlsx", regex="^(xlsx|csv)$"),
    db: Session = Depends(get_db),
):
    crawl = db.query(Crawl).filter(Crawl.id == crawl_id).first()
    if not crawl:
        raise HTTPException(status_code=404, detail="Crawl not found")
    if crawl.status not in ("completed", "cancelled"):
        raise HTTPException(status_code=400, detail="Crawl is not completed yet")

    date_str = date.today().strftime("%Y-%m-%d")
    filename = f"crawl_{crawl_id[:8]}_{date_str}"

    if format == "xlsx":
        data = export_crawl_to_excel(crawl_id, db)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
        )

    data = export_crawl_to_csv(crawl_id, db)
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
    )
