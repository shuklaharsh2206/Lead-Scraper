import sys

from scraper.plugins.indiamart.engine import IndiaMArtEngine


def progress(pct, msg, count):
    print(f"[{pct}%] {msg} ({count})", flush=True)


engine = IndiaMArtEngine()
results = engine.run("interior designer", "Delhi", 2, progress)
print("RESULTS", len(results))
for r in results:
    print(f"  {r.name} | {r.phone_number} | {r.location}")
