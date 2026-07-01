from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Search, Lead
from api.schemas import ResultsResponse, LeadOut

router = APIRouter()


@router.get("/results/{search_id}", response_model=ResultsResponse)
def get_results(search_id: str, db: Session = Depends(get_db)):
    search = db.query(Search).filter(Search.id == search_id).first()
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")

    leads = db.query(Lead).filter(Lead.search_id == search_id).all()

    return ResultsResponse(
        search_id=search_id,
        source_id=search.source_id,
        total=len(leads),
        leads=[LeadOut.model_validate(lead) for lead in leads],
    )
