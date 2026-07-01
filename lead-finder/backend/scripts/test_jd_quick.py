"""Quick JustDial engine smoke test."""
import sys

from scraper.registry import get_engine


def progress(pct, msg, count):
    print(f"[{pct:3d}%] {msg} ({count})", flush=True)


if __name__ == "__main__":
    total = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    engine = get_engine("justdial")
    leads = engine.run("manufacturer", "delhi", total, progress)
    print(f"\nDONE: {len(leads)}/{total}")
    for lead in leads:
        print(f"  {lead.name} | {lead.phone_number}")
