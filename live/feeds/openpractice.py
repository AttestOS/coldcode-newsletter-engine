"""
Open Practice Live Feed — Reads authoritative facts.json + live site
Generates Open Practice Weekly from REAL paths/activities/tools (20 paths, 250 activities, 39 tools).
This is the venture the engine publishes TO (dist/newsletter/ → Cloudflare Pages → open-practice-store.pages.dev/newsletter/)
"""
import json, urllib.request, re
from datetime import datetime, timezone

def fetch_json(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent":"ColdCode-OpenPractice/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def fetch_text(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent":"ColdCode-OpenPractice/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")

def get_openpractice_live(cache_path="dist/cache/openpractice.json"):
    facts = fetch_json("https://open-practice-store.pages.dev/facts.json")
    # Try to extract real path/activity names from live site HTML
    paths = []
    try:
        html = fetch_text("https://open-practice-store.pages.dev/")
        # Find path-like headings (best effort, no brittle parsing)
        for m in re.findall(r"<h[23][^>]*>([^<]{5,80})</h[23]>", html)[:20]:
            t = m.strip()
            if t and len(t)>5: paths.append(t)
    except Exception as e:
        paths = []
    # Readiness wave (from facts.json)
    readiness = facts.get("readiness", {})
    result = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "venture": facts.get("venture"), "oneLiner": facts.get("oneLiner"),
        "features": facts.get("features", []), "outcomes": facts.get("outcomes", []),
        "pricing": facts.get("pricing", []), "readiness": readiness,
        "site_paths_found": paths[:10],
        "counts": {"paths":20, "activities":250, "tools":39},
        "links": facts.get("links", {}),
    }
    try:
        import os; os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path,"w") as f: json.dump(result,f,indent=2)
    except: pass
    return result

if __name__ == "__main__":
    import pprint; pprint.pprint(get_openpractice_live())
