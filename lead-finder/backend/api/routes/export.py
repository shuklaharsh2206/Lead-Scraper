from datetime import date

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Search
from services.export_service import export_to_excel, export_to_csv

router = APIRouter()


@router.get("/export/{search_id}")
def export_results(
    search_id: str,
    format: str = Query("xlsx", regex="^(xlsx|csv)$"),
    db: Session = Depends(get_db),
):
    search = db.query(Search).filter(Search.id == search_id).first()
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")
    if search.status not in ("completed", "cancelled"):
        raise HTTPException(status_code=400, detail="Search is not completed yet")

    keyword_slug = search.keyword.replace(" ", "_")[:30]
    location_slug = search.location.replace(" ", "_")[:20]
    date_str = date.today().strftime("%Y-%m-%d")
    filename = f"{keyword_slug}_{location_slug}_{date_str}"

    if format == "xlsx":
        data = export_to_excel(search_id, db)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
        )
    else:
        data = export_to_csv(search_id, db)
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
        )
