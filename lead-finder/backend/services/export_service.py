import io
from datetime import datetime

import pandas as pd
from sqlalchemy.orm import Session

from db.models import Search, Lead


def export_to_excel(search_id: str, db: Session) -> bytes:
    search = db.query(Search).filter(Search.id == search_id).first()
    leads = db.query(Lead).filter(Lead.search_id == search_id).all()

    rows = []
    for lead in leads:
        rows.append({
            "Source": lead.source,
            "Name": lead.name,
            "Phone": lead.phone_number,
            "Website": lead.website,
            "Address": lead.address,
            "Category": lead.category,
            "Location": lead.location,
            "Rating": lead.reviews_average,
            "Reviews": lead.reviews_count,
            "Latitude": lead.latitude,
            "Longitude": lead.longitude,
            "Source Link": lead.source_url,
        })

    leads_df = pd.DataFrame(rows)

    with_phone = sum(1 for lead in leads if lead.phone_number)
    with_website = sum(1 for lead in leads if lead.website)
    avg_rating = (
        round(sum(l.reviews_average for l in leads if l.reviews_average) / max(1, sum(1 for l in leads if l.reviews_average)), 2)
        if any(l.reviews_average for l in leads) else None
    )

    summary_rows = [{
        "Source": search.source_id if search else "",
        "Keyword": search.keyword if search else "",
        "Location": search.location if search else "",
        "Search Date": search.created_at.strftime("%Y-%m-%d %H:%M") if search and search.created_at else "",
        "Total Leads": len(leads),
        "With Phone": with_phone,
        "With Website": with_website,
        "Average Rating": avg_rating,
    }]
    summary_df = pd.DataFrame(summary_rows)

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        leads_df.to_excel(writer, sheet_name="Leads", index=False)
        summary_df.to_excel(writer, sheet_name="Search Summary", index=False)

    return buffer.getvalue()


def export_to_csv(search_id: str, db: Session) -> bytes:
    leads = db.query(Lead).filter(Lead.search_id == search_id).all()

    rows = []
    for lead in leads:
        rows.append({
            "Source": lead.source,
            "Name": lead.name,
            "Phone": lead.phone_number,
            "Website": lead.website,
            "Address": lead.address,
            "Category": lead.category,
            "Location": lead.location,
            "Rating": lead.reviews_average,
            "Reviews": lead.reviews_count,
            "Latitude": lead.latitude,
            "Longitude": lead.longitude,
            "Source Link": lead.source_url,
        })

    df = pd.DataFrame(rows)
    return df.to_csv(index=False).encode("utf-8")
