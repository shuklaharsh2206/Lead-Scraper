import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db.database import init_db
from api.routes import sources, search, results, export, crawl, searches, crawl_export, pipeline, pipeline_export, location, all_leads
from services.progress_service import set_event_loop

app = FastAPI(title="Lead Finder API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(sources.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(results.router, prefix="/api")
app.include_router(export.router, prefix="/api")
app.include_router(searches.router, prefix="/api")
app.include_router(crawl.router, prefix="/api")
app.include_router(crawl_export.router, prefix="/api")
app.include_router(pipeline.router, prefix="/api")
app.include_router(pipeline_export.router, prefix="/api")
app.include_router(location.router, prefix="/api")
app.include_router(all_leads.router, prefix="/api")


@app.on_event("startup")
async def on_startup():
    init_db()
    set_event_loop(asyncio.get_event_loop())


@app.get("/")
def root():
    return {"status": "Lead Finder API is running"}
