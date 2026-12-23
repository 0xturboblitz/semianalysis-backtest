"""Save the public (logged-out) text of every SemiAnalysis newsletter post."""
import gzip, html, json, pathlib, re, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).parent / "data/raw"
ROOT.mkdir(parents=True, exist_ok=True)
NL, WP = "https://newsletter.semianalysis.com", "https://semianalysis.com/wp-json/wp/v2/posts"

def get(url):
    for wait in (20, 40, 80, 160):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"}), timeout=60)
            b = r.read()
            return (gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b).decode()
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get("Retry-After") or wait))
    raise RuntimeError(f"still rate limited: {url}")

def save(slug, title, date, audience, body):
    body = re.sub(r"<(script|style).*?</\1>", "", body or "", flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</(p|h\d|li|div|blockquote)>", "\n", body)))
    text = re.split(r"\n[^\n]*(?:Subscribe for full access|Model access not included)", text)[0]
    (ROOT / f"{slug}.json").write_text(json.dumps(dict(slug=slug, title=html.unescape(title), date=date, audience=audience, text=re.sub(r"\n\s*\n+", "\n", text))))

slugs = re.findall(r"/p/([^<]+)</loc>", get(f"{NL}/sitemap.xml"))
with ThreadPoolExecutor(3) as ex:
    pages = ex.map(lambda i: json.loads(get(f"{WP}?per_page=50&page={i}&_fields=slug,date_gmt,title,content")), range(1, 7))
    for p in (p for page in pages for p in page):
        if not (ROOT / f"{p['slug']}.json").exists():
            save(p["slug"], p["title"]["rendered"], p["date_gmt"], "wp", p["content"]["rendered"])
print("wordpress", len(list(ROOT.glob("*.json"))), flush=True)
for s in slugs:
    if not (ROOT / f"{s}.json").exists():
        p = json.loads(get(f"{NL}/api/v1/posts/{s}"))
        save(s, p["title"], p["post_date"], p["audience"], p.get("body_html"))
        time.sleep(2)
print("total", len(list(ROOT.glob("*.json"))), "sitemap", len(slugs))
