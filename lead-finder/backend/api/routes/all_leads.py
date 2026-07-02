from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Lead
from api.schemas import AllLeadOut, AllLeadsResponse, LeadFilterOptions
from services.all_leads_export_service import export_all_leads_to_csv, export_all_leads_to_excel
from services.source_names import canonical_source

router = APIRouter()


SORT_COLUMNS = {
    "name": Lead.name,
    "phone_number": Lead.phone_number,
    "website": Lead.website,
    "address": Lead.address,
    "category": Lead.category,
    "location": Lead.location,
    "source": Lead.source,
    "reviews_average": Lead.reviews_average,
    "reviews_count": Lead.reviews_count,
    "created_at": Lead.created_at,
}


def _apply_filters(
    query,
    source_id: Optional[str],
    keyword: Optional[str],
    location: Optional[str],
    has_phone: bool,
    has_website: bool,
    q: Optional[str],
):
    if source_id:
        query = query.filter(func.lower(Lead.source) == source_id.strip().lower())
    if keyword:
        query = query.filter(Lead.category.ilike(f"%{keyword}%"))
    if location:
        query = query.filter(Lead.location.ilike(f"%{location}%"))
    if has_phone:
        query = query.filter(Lead.phone_number.isnot(None), Lead.phone_number != "")
    if has_website:
        query = query.filter(Lead.website.isnot(None), Lead.website != "")
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Lead.name.ilike(like),
                Lead.address.ilike(like),
                Lead.phone_number.ilike(like),
                Lead.website.ilike(like),
                Lead.domain.ilike(like),
            )
        )
    return query


def _to_out(lead: Lead) -> AllLeadOut:
    return AllLeadOut(
        id=lead.id,
        search_id=lead.search_id,
        source=canonical_source(lead.source),
        source_url=lead.source_url,
        name=lead.name,
        address=lead.address,
        phone_number=lead.phone_number,
        website=lead.website,
        domain=lead.domain,
        category=lead.category,
        location=lead.location,
        reviews_count=lead.reviews_count,
        reviews_average=lead.reviews_average,
        latitude=lead.latitude,
        longitude=lead.longitude,
        created_at=lead.created_at.isoformat() if lead.created_at else None,
    )


@router.get("/leads", response_model=AllLeadsResponse)
def list_all_leads(
    source_id: Optional[str] = None,
    keyword: Optional[str] = None,
    location: Optional[str] = None,
    has_phone: bool = False,
    has_website: bool = False,
    q: Optional[str] = None,
    sort_by: str = "created_at",
    sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(Lead)
    query = _apply_filters(query, source_id, keyword, location, has_phone, has_website, q)

    total = query.count()

    sort_col = SORT_COLUMNS.get(sort_by, Lead.created_at)
    query = query.order_by(sort_col.desc() if sort_dir == "desc" else sort_col.asc())

    leads = query.offset((page - 1) * page_size).limit(page_size).all()

    return AllLeadsResponse(
        total=total,
        page=page,
        page_size=page_size,
        leads=[_to_out(lead) for lead in leads],
    )


@router.get("/leads/filters", response_model=LeadFilterOptions)
def get_lead_filters(db: Session = Depends(get_db)):
    sources = sorted({canonical_source(row[0]) for row in db.query(Lead.source).distinct() if row[0]})
    categories = sorted({row[0] for row in db.query(Lead.category).distinct() if row[0]})
    locations = sorted({row[0] for row in db.query(Lead.location).distinct() if row[0]})
    return LeadFilterOptions(sources=sources, categories=categories, locations=locations)


@router.get("/leads/export")
def export_all_leads(
    source_id: Optional[str] = None,
    keyword: Optional[str] = None,
    location: Optional[str] = None,
    has_phone: bool = False,
    has_website: bool = False,
    q: Optional[str] = None,
    format: str = Query("xlsx", pattern="^(xlsx|csv)$"),
    db: Session = Depends(get_db),
):
    query = db.query(Lead)
    query = _apply_filters(query, source_id, keyword, location, has_phone, has_website, q)
    leads = query.order_by(Lead.created_at.desc()).all()

    keyword_slug = (keyword or "All").replace(" ", "_")[:30]
    location_slug = (location or "All").replace(" ", "_")[:20]
    date_str = date.today().strftime("%Y-%m-%d")
    filename = f"{keyword_slug}_{location_slug}_{date_str}"

    if format == "xlsx":
        data = export_all_leads_to_excel(leads)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
        )
    else:
        data = export_all_leads_to_csv(leads)
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
        )
