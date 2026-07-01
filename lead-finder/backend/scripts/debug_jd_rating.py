import re
import time
import winreg

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By

version_main = None
try:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon") as key:
        version_main = int(winreg.QueryValueEx(key, "version")[0].split(".")[0])
except Exception:
    pass

opts = uc.ChromeOptions()
opts.add_argument("--start-maximized")
driver = uc.Chrome(options=opts, use_subprocess=True, version_main=version_main)
driver.get("https://www.justdial.com/delhi/restaurant")
time.sleep(6)
links = [
    a.get_attribute("href")
    for a in driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
][:1]
url = links[0]
print("profile", url)
driver.get(url)
time.sleep(5)
html = driver.page_source
print("title", driver.title)
for m in re.finditer(
    r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I
):
    print("JSONLD:", m.group(1)[:500])
classes = set(re.findall(r'class="([^"]*rating[^"]*)"', html, re.I))
print("rating classes:", list(classes)[:25])
body = driver.find_element(By.TAG_NAME, "body").text
for line in body.splitlines()[:60]:
    if re.search(r"\d\.\d|rating|review|Ratings", line, re.I):
        print("LINE:", line[:120])
# try common patterns in html
for pat in (
    r"(\d+\.\d)\s*\((\d+)\)",
    r"(\d+\.\d)\s*/\s*5",
    r"(\d+)\s*Ratings",
    r"ratingValue",
    r"reviewCount",
):
    hits = re.findall(pat, html, re.I)
    if hits:
        print(f"PAT {pat}:", hits[:5])
driver.quit()
