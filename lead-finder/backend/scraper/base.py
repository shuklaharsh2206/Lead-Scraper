from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LeadResult:
    name: str = None
    address: str = None
    phone_number: str = None
    website: str = None
    domain: str = None
    category: str = None
    location: str = None
    reviews_count: int = None
    reviews_average: float = None
    latitude: float = None
    longitude: float = None
    source: str = None
    source_url: str = None


class BaseScraperEngine(ABC):
    SOURCE_ID: str = ""
    DISPLAY_NAME: str = ""

    @abstractmethod
    def run(
        self,
        keyword: str,
        location: str,
        total: int,
        progress_callback: callable,
        lead_callback: callable = None,
        radius: str | None = None,
        lat: float | None = None,
        lng: float | None = None,
    ) -> list[LeadResult]:
        """
        progress_callback(percent, status, found) — called on progress updates
        lead_callback(lead: LeadResult) — optional, called immediately when each lead is confirmed
        radius — optional search radius (Google Maps only), e.g. "5km"
        lat/lng — optional precise coordinates (Google Maps "near me"), overrides text geocoding
        """
        pass

    @abstractmethod
    def validate_inputs(self, keyword: str, location: str) -> tuple[bool, str]:
        pass
