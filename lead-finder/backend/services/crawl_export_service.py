import io

import pandas as pd
from sqlalchemy.orm import Session

from db.models import Crawl, CrawlResult


def export_crawl_to_excel(crawl_id: str, db: Session) -> bytes:
    crawl = db.query(Crawl).filter(Crawl.id == crawl_id).first()
    rows = db.query(CrawlResult).filter(CrawlResult.crawl_id == crawl_id).all()

    data = []
    for r in rows:
        data.append({
            "Domain": r.domain,
            "Company": r.company_name,
            "Contact Name": r.contact_name,
            "Role": r.role,
            "Email": r.email,
            "Phone": r.phone,
            "LinkedIn": r.linkedin_url,
            "Source Page": r.source_page,
            "Status": r.status,
            "Pages Scanned": r.pages_scanned,
        })

    df = pd.DataFrame(data)

    with_email = sum(1 for r in rows if r.email)
    with_phone = sum(1 for r in rows if r.phone)
    summary_df = pd.DataFrame([{
        "Crawl Date": crawl.created_at.strftime("%Y-%m-%d %H:%M") if crawl and crawl.created_at else "",
        "Sites Crawled": crawl.total_sites if crawl else 0,
        "Contacts Found": len(rows),
        "With Email": with_email,
        "With Phone": with_phone,
    }])

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Crawl Results", index=False)
        summary_df.to_excel(writer, sheet_name="Summary", index=False)

    return buffer.getvalue()


def export_crawl_to_csv(crawl_id: str, db: Session) -> bytes:
    rows = db.query(CrawlResult).filter(CrawlResult.crawl_id == crawl_id).all()
    data = []
    for r in rows:
        data.append({
            "Domain": r.domain,
            "Company": r.company_name,
            "Contact Name": r.contact_name,
            "Role": r.role,
            "Email": r.email,
            "Phone": r.phone,
            "LinkedIn": r.linkedin_url,
            "Source Page": r.source_page,
            "Status": r.status,
            "Pages Scanned": r.pages_scanned,
        })
    df = pd.DataFrame(data)
    return df.to_csv(index=False).encode("utf-8")
