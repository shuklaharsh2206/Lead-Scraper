"""Quick integration test: JustDial + Sulekha (~10 leads each)."""
import json
import sys
import time

from scraper.registry import get_engine

TESTS = [
    ("justdial", "hotel", "Noida", 10),
    ("justdial", "restaurants", "Delhi", 10),
    ("sulekha", "plumber", "Mumbai", 10),
    ("sulekha", "hotels", "Noida", 10),
]

def run_one(source_id: str, keyword: str, location: str, total: int) -> dict:
    engine = get_engine(source_id)
    progress_log: list[dict] = []
    leads: list[dict] = []

    def progress_callback(percent: int, status: str, found: int) -> None:
        progress_log.append({"percent": percent, "status": status, "found": found})
        print(f"  [{percent:3d}%] {status} (found={found})", flush=True)

    def lead_callback(lead) -> None:
        leads.append({
            "name": lead.name,
            "phone": lead.phone_number,
            "website": lead.website,
            "rating": lead.reviews_average,
        })
        print(f"  + {lead.name} | {lead.phone_number}", flush=True)

    t0 = time.time()
    try:
        results = engine.run(
            keyword, location, total, progress_callback, lead_callback
        )
        elapsed = round(time.time() - t0, 1)
        return {
            "source": source_id,
            "keyword": keyword,
            "location": location,
            "target": total,
            "returned": len(results),
            "callbacks": len(leads),
            "elapsed_sec": elapsed,
            "final_status": progress_log[-1]["status"] if progress_log else "",
            "final_percent": progress_log[-1]["percent"] if progress_log else 0,
            "sample": leads[:3],
            "ok": len(results) >= min(5, total) or (len(results) > 0 and "Completed" in (progress_log[-1]["status"] if progress_log else "")),
            "error": None,
        }
    except Exception as e:
        return {
            "source": source_id,
            "keyword": keyword,
            "location": location,
            "target": total,
            "returned": len(leads),
            "callbacks": len(leads),
            "elapsed_sec": round(time.time() - t0, 1),
            "error": str(e),
            "sample": leads[:3],
            "ok": False,
        }


def main() -> None:
    out = []
    for source_id, keyword, location, total in TESTS:
        print(f"\n{'='*60}\n{source_id.upper()} | {keyword} | {location} | target={total}\n{'='*60}", flush=True)
        result = run_one(source_id, keyword, location, total)
        out.append(result)
        print(json.dumps(result, indent=2), flush=True)

    print(f"\n{'='*60}\nSUMMARY\n{'='*60}", flush=True)
    for r in out:
        status = "PASS" if r.get("ok") else "FAIL"
        err = f" — {r['error']}" if r.get("error") else ""
        print(
            f"{status}: {r['source']} {r['keyword']}/{r['location']} "
            f"→ {r.get('returned', 0)}/{r['target']} in {r.get('elapsed_sec')}s{err}",
            flush=True,
        )

    fails = sum(1 for r in out if not r.get("ok"))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
