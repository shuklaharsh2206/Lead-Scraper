import re
import json
import requests

r = requests.get("https://www.hagerstone.com/", headers={"User-Agent": "Mozilla/5.0"})
for m in re.finditer(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    r.text,
    re.S | re.I,
):
    print(m.group(1)[:2000])
    print("---")
