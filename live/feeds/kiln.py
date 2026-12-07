"""
KiLN Live Feed — Hub Operations System of Record
Reads authoritative facts.json from KiLN edge + mirror (byte-identical per estate invariant).
Features: Cohorts, Ventures, Milestones, Ledger (14 categories), Grants, Roles (7), Reports, Offline.
Pricing: Starter $99/mo, Growth $299/mo, Institutional $799/mo, Implementation $1500
No creds needed for public facts. Private KiLN API (if KILN_API_URL/KEY env) for live cohort/ledger data.
"""
import json, os, urllib.request
from datetime import datetime, timezone

def fetch_json(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent":"ColdCode-KiLN/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def get_kiln_live(cache_path="dist/cache/kiln.json"):
    # Private KiLN API first (temp creds via env, never in repo)
    api_url = os.environ.get("KILN_API_URL","").strip()
    api_key = os.environ.get("KILN_API_KEY","").strip()
    private = None
    if api_url and api_key:
        try:
            req = urllib.request.Request(api_url, headers={"Authorization":f"Bearer {api_key}","User-Agent":"ColdCode-KiLN/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                private = json.loads(r.read().decode())
        except Exception as e:
            private = {"error": str(e)}
    # Public authoritative facts (edge + mirror, verify byte-identical in CI)
    facts_edge = fetch_json("https://kiln.coldcode-si-labs.workers.dev/facts.json")
    try:
        facts_mirror = fetch_json("https://kiln-store-aq9.pages.dev/facts.json")
        byte_identical = (facts_edge == facts_mirror)
    except:
        byte_identical = False
        facts_mirror = {}
    result = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "venture": facts_edge.get("venture"),
        "oneLiner": facts_edge.get("oneLiner"),
        "features": facts_edge.get("features", []),
        "outcomes": facts_edge.get("outcomes", []),
        "pricing": facts_edge.get("pricing", []),
        "links": facts_edge.get("links", {}),
        "byte_identical_mirror_edge": byte_identical,
        "private_api": private,
        "counts": {"ledger_categories":14, "staff_roles":7, "venture_statuses":6},
    }
    try:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path,"w") as f: json.dump(result,f,indent=2)
    except: pass
    return result

if __name__ == "__main__":
    import pprint; pprint.pprint(get_kiln_live())
