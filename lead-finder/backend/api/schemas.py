from pydantic import BaseModel
from typing import Optional


class SearchRequest(BaseModel):
    source_id: str = "google_maps"
    keyword: str
    location: str
    radius: Optional[str] = None
    total: int = 50
    lat: Optional[float] = None
    lng: Optional[float] = None


class SearchResponse(BaseModel):
    search_id: str
    status: str


class LeadOut(BaseModel):
    id: str
    source: Optional[str]
    source_url: Optional[str]
    name: Optional[str]
    address: Optional[str]
    phone_number: Optional[str]
    website: Optional[str]
    domain: Optional[str]
    category: Optional[str]
    location: Optional[str]
    reviews_count: Optional[int]
    reviews_average: Optional[float]
    latitude: Optional[float]
    longitude: Optional[float]

    class Config:
        from_attributes = True


class ResultsResponse(BaseModel):
    search_id: str
    source_id: str
    total: int
    leads: list[LeadOut]


class SearchSummary(BaseModel):
    id: str
    source_id: str
    keyword: str
    location: str
    status: str
    total_results: int
    created_at: Optional[str]

    class Config:
        from_attributes = True


class ExcelParseResponse(BaseModel):
    urls: list[str]
    count: int
    column_used: str
    total_rows: int


class CrawlRequest(BaseModel):
    input_mode: str = "paste"  # paste | from_search | excel
    urls: Optional[list[str]] = None
    source_search_id: Optional[str] = None
    lead_filter: str = "website_only"  # website_only | website_and_phone | all
    max_pages_per_site: int = 10
    max_depth: int = 2
    timeout_sec: int = 15
    priority_paths: list[str] = ["contact", "about", "team"]
    require_contact: bool = True


class CrawlResponse(BaseModel):
    crawl_id: str
    status: str
    total_sites: int = 0


class CrawlResultOut(BaseModel):
    id: str
    domain: Optional[str]
    company_name: Optional[str]
    contact_name: Optional[str]
    role: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    linkedin_url: Optional[str]
    source_page: Optional[str]
    status: Optional[str]
    pages_scanned: Optional[int]

    class Config:
        from_attributes = True


class CrawlResultsResponse(BaseModel):
    crawl_id: str
    total: int
    results: list[CrawlResultOut]


class PipelineRequest(BaseModel):
    keyword: str
    location: str
    total: int = 20


class PipelineResponse(BaseModel):
    job_id: str
    status: str


class PipelineLeadOut(BaseModel):
    id: str
    full_name: Optional[str]
    designation: Optional[str]
    company: Optional[str]
    location: Optional[str]
    linkedin_url: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    website: Optional[str]
    quality_score: Optional[int]
    source_tags: Optional[str]

    class Config:
        from_attributes = True


class PipelineResultsResponse(BaseModel):
    job_id: str
    total: int
    leads: list[PipelineLeadOut]


class AllLeadOut(BaseModel):
    id: str
    search_id: str
    source: Optional[str]
    source_url: Optional[str]
    name: Optional[str]
    address: Optional[str]
    phone_number: Optional[str]
    website: Optional[str]
    domain: Optional[str]
    category: Optional[str]
    location: Optional[str]
    reviews_count: Optional[int]
    reviews_average: Optional[float]
    latitude: Optional[float]
    longitude: Optional[float]
    created_at: Optional[str]


class AllLeadsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    leads: list[AllLeadOut]


class LeadFilterOptions(BaseModel):
    sources: list[str]
    categories: list[str]
    locations: list[str]
