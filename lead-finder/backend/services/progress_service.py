import asyncio
import time
from typing import Dict, List

# In-memory store: search_id -> latest progress dict
_progress: Dict[str, dict] = {}

# Per-search asyncio Events to wake up SSE streams
_events: Dict[str, asyncio.Event] = {}

# Per-search lead queues: search_id -> list of unsent lead dicts
_lead_queues: Dict[str, List[dict]] = {}

# Cancel flags for searches and crawls (keyed by job id)
_cancelled: Dict[str, bool] = {}

# The running event loop — captured once so background threads can signal it safely
_loop: asyncio.AbstractEventLoop | None = None


class JobCancelled(Exception):
    """Raised when the user stops a running search or crawl."""
    pass


def set_event_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _loop
    _loop = loop


def _signal_event(search_id: str) -> None:
    """Signal the asyncio Event safely from any thread."""
    event = _events.get(search_id)
    if not event:
        return
    if _loop and _loop.is_running():
        _loop.call_soon_threadsafe(event.set)
    else:
        event.set()


def init_progress(search_id: str) -> None:
    _progress[search_id] = {"percent": 0, "status": "Initializing search", "found": 0}
    _events[search_id] = asyncio.Event()
    _lead_queues[search_id] = []
    _cancelled[search_id] = False


def request_cancel(job_id: str) -> bool:
    """Mark a job as cancelled, close its browser, and notify SSE listeners."""
    if job_id not in _progress:
        return False
    _cancelled[job_id] = True
    current = _progress.get(job_id, {})
    update_progress(
        job_id,
        current.get("percent", 0),
        "Stopping...",
        current.get("found", 0),
    )
    try:
        from scraper.browser import cleanup_job_browser
        cleanup_job_browser(job_id)
    except Exception:
        pass
    return True


def is_cancelled(job_id: str) -> bool:
    return _cancelled.get(job_id, False)


def check_cancelled(job_id: str) -> None:
    if is_cancelled(job_id):
        raise JobCancelled()


def abort_if_cancelled() -> None:
    """Raise JobCancelled when the current thread has a stopped job."""
    try:
        from scraper.browser import current_job_id
        job_id = current_job_id()
    except Exception:
        job_id = None
    if job_id:
        check_cancelled(job_id)


def interruptible_sleep(seconds: float, job_id: str | None = None, step: float = 0.15) -> None:
    """Sleep in short slices so Stop takes effect without waiting the full duration."""
    if seconds <= 0:
        return
    if job_id is None:
        try:
            from scraper.browser import current_job_id
            job_id = current_job_id()
        except Exception:
            job_id = None
    if not job_id:
        time.sleep(seconds)
        return
    deadline = time.monotonic() + seconds
    while True:
        check_cancelled(job_id)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        time.sleep(min(step, remaining))


def update_progress(search_id: str, percent: int, status: str, found: int) -> None:
    _progress[search_id] = {"percent": percent, "status": status, "found": found}
    _signal_event(search_id)


def push_lead(search_id: str, lead: dict) -> None:
    if search_id in _lead_queues:
        _lead_queues[search_id].append(lead)
    _signal_event(search_id)


def pop_leads(search_id: str) -> List[dict]:
    queue = _lead_queues.get(search_id, [])
    if queue:
        leads = list(queue)
        queue.clear()
        return leads
    return []


def get_progress(search_id: str) -> dict | None:
    return _progress.get(search_id)


async def wait_for_update(search_id: str) -> None:
    event = _events.get(search_id)
    if event:
        await event.wait()
        event.clear()


def cleanup(search_id: str) -> None:
    _progress.pop(search_id, None)
    _events.pop(search_id, None)
    _lead_queues.pop(search_id, None)
    _cancelled.pop(search_id, None)
