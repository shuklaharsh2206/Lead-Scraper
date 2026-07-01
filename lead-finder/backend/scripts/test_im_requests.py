import re

import requests

url = "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1"
r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
print("len", len(r.text))
print("proddetail count", len(re.findall("proddetail", r.text)))
for m in re.findall(r"proddetail/[^\"']+", r.text)[:5]:
    print(" ", m)
