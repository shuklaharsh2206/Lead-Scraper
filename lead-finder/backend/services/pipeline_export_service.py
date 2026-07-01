import io

import pandas as pd
from sqlalchemy.orm import Session

from db.models import PipelineJob, PipelineLead


def export_pipeline_to_excel(job_id: str, db: Session) -> bytes:
    job = db.query(PipelineJob).filter(PipelineJob.id == job_id).first()
    rows = db.query(PipelineLead).filter(PipelineLead.job_id == job_id).all()

    data = []
    for r in rows:
        data.append({
            "Name": r.full_name,
            "Designation": r.designation,
            "Company": r.company,
            "Location": r.location,
            "LinkedIn URL": r.linkedin_url,
            "Mobile": r.phone,
            "Email": r.email,
            "Website": r.website,
            "Quality Score": r.quality_score,
            "Source Tags": r.source_tags,
        })

    df = pd.DataFrame(data)
    with_email = sum(1 for r in rows if r.email)
    with_phone = sum(1 for r in rows if r.phone)
    avg_score = round(sum(r.quality_score or 0 for r in rows) / max(len(rows), 1), 1)

    summary_df = pd.DataFrame([{
        "Keyword": job.keyword if job else "",
        "Location": job.location if job else "",
        "Run Date": job.created_at.strftime("%Y-%m-%d %H:%M") if job and job.created_at else "",
        "Decision Makers": len(rows),
        "With Email": with_email,
        "With Phone": with_phone,
        "Avg Quality Score": avg_score,
    }])

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Decision Makers", index=False)
        summary_df.to_excel(writer, sheet_name="Summary", index=False)

    return buffer.getvalue()


def export_pipeline_to_csv(job_id: str, db: Session) -> bytes:
    rows = db.query(PipelineLead).filter(PipelineLead.job_id == job_id).all()
    data = []
    for r in rows:
        data.append({
            "Name": r.full_name,
            "Designation": r.designation,
            "Company": r.company,
            "Location": r.location,
            "LinkedIn URL": r.linkedin_url,
            "Mobile": r.phone,
            "Email": r.email,
            "Website": r.website,
            "Quality Score": r.quality_score,
            "Source Tags": r.source_tags,
        })
    df = pd.DataFrame(data)
    return df.to_csv(index=False).encode("utf-8")
