import io
import re
from typing import Optional

import pandas as pd

from crawler.engine import normalize_seed

_URL_HINTS = (
    "website", "web site", "web", "url", "domain", "site", "homepage",
    "home page", "link", "website url", "web address", "company website",
)

_URL_LIKE = re.compile(
    r"(?:https?://|www\.)[a-zA-Z0-9][-a-zA-Z0-9.]*\.[a-zA-Z]{2,}|"
    r"[a-zA-Z0-9][-a-zA-Z0-9]*\.[a-zA-Z]{2,}(?:/[^\s]*)?",
    re.IGNORECASE,
)


def _normalize_column(name: str) -> str:
    return re.sub(r"[\s_\-]+", " ", str(name).strip().lower())


def _cell_looks_like_url(value: str) -> bool:
    if not value or not isinstance(value, str):
        return False
    v = value.strip()
    if not v or v.lower() in ("nan", "none", "n/a", "-"):
        return False
    return bool(_URL_LIKE.search(v)) or "." in v


def _pick_column(df: pd.DataFrame) -> Optional[str]:
    if df.empty or df.columns.empty:
        return None

    # Match by header name
    for col in df.columns:
        norm = _normalize_column(col)
        if any(hint in norm for hint in _URL_HINTS):
            return col

    # Fall back: column with the most URL-like values
    best_col = None
    best_score = 0
    for col in df.columns:
        series = df[col].dropna().astype(str)
        score = sum(1 for v in series if _cell_looks_like_url(v))
        if score > best_score:
            best_score = score
            best_col = col

    return best_col if best_score > 0 else None


def _read_dataframe(file_bytes: bytes, filename: str) -> pd.DataFrame:
    lower = filename.lower()
    if lower.endswith(".csv"):
        for encoding in ("utf-8", "latin-1", "cp1252"):
            try:
                return pd.read_csv(io.BytesIO(file_bytes), encoding=encoding)
            except UnicodeDecodeError:
                continue
        return pd.read_csv(io.BytesIO(file_bytes))

    return pd.read_excel(io.BytesIO(file_bytes))


def parse_urls_from_excel(file_bytes: bytes, filename: str) -> dict:
    df = _read_dataframe(file_bytes, filename)
    if df.empty:
        raise ValueError("The file is empty")

    column = _pick_column(df)
    if not column:
        raise ValueError(
            "Could not find a website column. Name a column 'Website', 'URL', or 'Domain'."
        )

    raw_values = df[column].dropna().astype(str).tolist()
    urls: list[str] = []
    seen: set[str] = set()

    for raw in raw_values:
        value = raw.strip()
        if not value or value.lower() in ("nan", "none", "n/a", "-"):
            continue
        normalized = normalize_seed(value)
        if normalized and normalized not in seen:
            seen.add(normalized)
            urls.append(normalized)

    if not urls:
        raise ValueError(f"No valid websites found in column '{column}'")

    return {
        "urls": urls,
        "count": len(urls),
        "column_used": str(column),
        "total_rows": len(df),
    }
