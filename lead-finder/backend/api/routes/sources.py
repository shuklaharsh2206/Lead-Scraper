from fastapi import APIRouter
from scraper.registry import list_sources

router = APIRouter()


@router.get("/sources")
def get_sources():
    return list_sources()
