"""Tell IndexNow search engines (Bing, Yandex, Seznam, Naver…) about every page in the live sitemap.

Run after a publish has gone live:  python3 tools/indexnow.py [https://augmented.reality.design]
Python standard library only. The key file <KEY>.txt sits at the site root; the key is public by design.
"""
import json
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

KEY = "3270cca7e9ed6df965bbdca2cbdec689"
ENDPOINT = "https://api.indexnow.org/indexnow"


def main() -> None:
    site = (sys.argv[1] if len(sys.argv) > 1 else "https://augmented.reality.design").rstrip("/")
    host = urlparse(site).netloc
    with urllib.request.urlopen(f"{site}/sitemap.xml", timeout=60) as r:
        urls = re.findall(r"<loc>\s*(.*?)\s*</loc>", r.read().decode())
    urls = [u.replace("&amp;", "&") for u in urls if urlparse(u).netloc == host]
    status = 0
    for i in range(0, len(urls), 10000):  # IndexNow accepts up to 10,000 URLs per request
        body = json.dumps({"host": host, "key": KEY, "keyLocation": f"https://{host}/{KEY}.txt",
                           "urlList": urls[i:i + 10000]}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                status = r.status
        except urllib.error.HTTPError as e:
            status = e.code
            print(f"IndexNow error {e.code}: {e.read().decode(errors='replace')[:300]}")
    print(f"IndexNow: sent {len(urls)} URLs for {host}, HTTP {status}")
    sys.exit(0 if status in (200, 202) else 1)


if __name__ == "__main__":
    main()
