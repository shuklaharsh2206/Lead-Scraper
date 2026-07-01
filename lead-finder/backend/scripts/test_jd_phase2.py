import sys

from scraper.plugins.justdial.engine import JustDialEngine


def progress(pct, msg, count):
    print(f"[{pct}%] {msg} ({count})", flush=True)


engine = JustDialEngine()
leads = engine.run("restaurants", "Delhi", 5, progress)
print(f"\nFINAL: {len(leads)} leads")
for lead in leads:
    print(f"  {lead.name} | {lead.phone_number} | {lead.address}")
