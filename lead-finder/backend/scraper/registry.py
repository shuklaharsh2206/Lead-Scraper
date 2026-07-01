from scraper.base import BaseScraperEngine
from scraper.plugins.google_maps.engine import GoogleMapsEngine
from scraper.plugins.justdial.engine import JustDialEngine
from scraper.plugins.indiamart.engine import IndiaMArtEngine
from scraper.plugins.sulekha.engine import SulekhaEngine

_registry: dict[str, BaseScraperEngine] = {}


def register(engine_class: type[BaseScraperEngine]) -> None:
    _registry[engine_class.SOURCE_ID] = engine_class()


def get_engine(source_id: str) -> BaseScraperEngine:
    engine = _registry.get(source_id)
    if engine is None:
        raise ValueError(f"No engine registered for source_id: '{source_id}'")
    return engine


def list_sources() -> list[dict]:
    return [
        {"id": engine.SOURCE_ID, "name": engine.DISPLAY_NAME}
        for engine in _registry.values()
    ]


# Register all engines — add one line here per new source
register(GoogleMapsEngine)
register(JustDialEngine)
register(IndiaMArtEngine)
register(SulekhaEngine)
