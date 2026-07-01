from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Search
from api.schemas import SearchSummary

router = APIRouter()


@router.get("/searches", response_model=list[SearchSummary])
def list_searches(db: Session = Depends(get_db)):
    searches = (
        db.query(Search)
        .filter(Search.status == "completed")
        .order_by(Search.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        SearchSummary(
            id=s.id,
            source_id=s.source_id,
            keyword=s.keyword,
            location=s.location,
            status=s.status,
            total_results=s.total_results or 0,
            created_at=s.created_at.isoformat() if s.created_at else None,
        )
        for s in searches
    ]
