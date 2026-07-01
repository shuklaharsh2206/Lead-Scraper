import uuid
from datetime import datetime

from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from db.database import Base


def generate_uuid():
    return str(uuid.uuid4())


class Search(Base):
    __tablename__ = "searches"

    id = Column(String, primary_key=True, default=generate_uuid)
    source_id = Column(String, nullable=False, default="google_maps")
    keyword = Column(String, nullable=False)
    location = Column(String, nullable=False)
    radius = Column(String, nullable=True)
    status = Column(String, default="pending")  # pending|running|completed|failed
    total_results = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    leads = relationship("Lead", back_populates="search", cascade="all, delete-orphan")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True, default=generate_uuid)
    search_id = Column(String, ForeignKey("searches.id"), nullable=False)
    source = Column(String)
    source_url = Column(Text)
    name = Column(String)
    address = Column(Text)
    phone_number = Column(String)
    website = Column(String)
    domain = Column(String)
    category = Column(String)
    location = Column(String)
    reviews_count = Column(Integer)
    reviews_average = Column(Float)
    latitude = Column(Float)
    longitude = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    search = relationship("Search", back_populates="leads")


class Crawl(Base):
    __tablename__ = "crawls"

    id = Column(String, primary_key=True, default=generate_uuid)
    input_mode = Column(String, default="paste")  # paste | from_search
    source_search_id = Column(String, ForeignKey("searches.id"), nullable=True)
    status = Column(String, default="pending")  # pending|running|completed|failed
    max_pages_per_site = Column(Integer, default=10)
    max_depth = Column(Integer, default=2)
    timeout_sec = Column(Integer, default=15)
    priority_paths = Column(Text, default="contact,about,team")
    require_contact = Column(Integer, default=1)
    total_sites = Column(Integer, default=0)
    total_results = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    results = relationship("CrawlResult", back_populates="crawl", cascade="all, delete-orphan")


class CrawlResult(Base):
    __tablename__ = "crawl_results"

    id = Column(String, primary_key=True, default=generate_uuid)
    crawl_id = Column(String, ForeignKey("crawls.id"), nullable=False)
    domain = Column(String)
    company_name = Column(String)
    contact_name = Column(String)
    role = Column(String)
    email = Column(String)
    phone = Column(String)
    linkedin_url = Column(Text)
    source_page = Column(Text)
    status = Column(String, default="no_contact")  # enriched|partial|no_contact
    pages_scanned = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    crawl = relationship("Crawl", back_populates="results")


class PipelineJob(Base):
    __tablename__ = "pipeline_jobs"

    id = Column(String, primary_key=True, default=generate_uuid)
    keyword = Column(String, nullable=False)
    location = Column(String, nullable=False)
    total = Column(Integer, default=20)
    status = Column(String, default="pending")  # pending|running|completed|cancelled|failed
    total_results = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    leads = relationship("PipelineLead", back_populates="job", cascade="all, delete-orphan")


class PipelineLead(Base):
    __tablename__ = "pipeline_leads"

    id = Column(String, primary_key=True, default=generate_uuid)
    job_id = Column(String, ForeignKey("pipeline_jobs.id"), nullable=False)
    full_name = Column(String)
    designation = Column(String)
    company = Column(String)
    location = Column(String)
    linkedin_url = Column(Text)
    phone = Column(String)
    email = Column(String)
    website = Column(String)
    quality_score = Column(Integer, default=0)
    source_tags = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("PipelineJob", back_populates="leads")
