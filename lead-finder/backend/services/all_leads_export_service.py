import io

import pandas as pd

from db.models import Lead
from services.source_names import canonical_source


def _rows_from_leads(leads: list[Lead]) -> list[dict]:
    return [
        {
            "Source": canonical_source(lead.source),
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
            "Added": lead.created_at.strftime("%Y-%m-%d %H:%M") if lead.created_at else "",
        }
        for lead in leads
    ]


def export_all_leads_to_excel(leads: list[Lead]) -> bytes:
    df = pd.DataFrame(_rows_from_leads(leads))
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="All Leads", index=False)
    return buffer.getvalue()


def export_all_leads_to_csv(leads: list[Lead]) -> bytes:
    df = pd.DataFrame(_rows_from_leads(leads))
    return df.to_csv(index=False).encode("utf-8")
