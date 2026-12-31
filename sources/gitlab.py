import httpx
from urllib.parse import quote

API = "https://gitlab.com/api/v4"

def _headers(token: str | None) -> dict:
    return {"PRIVATE-TOKEN": token} if token else {}

def _project_id(slug: str) -> str:
    return quote(slug, safe="")

def latest_release(slug: str, token: str | None) -> dict | None:
    pid = _project_id(slug)
    r = httpx.get(f"{API}/projects/{pid}/releases", headers=_headers(token), timeout=15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    if not data:
        return None
    rel = data[0]
    return {
        "tag": rel.get("tag_name"),
        "date": rel.get("released_at"),
        "body": (rel.get("description") or "")[:1500],
        "url": rel.get("_links", {}).get("self") or rel.get("tag_name"),
    }

def latest_commit(slug: str, token: str | None) -> dict | None:
    pid = _project_id(slug)
    r = httpx.get(f"{API}/projects/{pid}/repository/commits?per_page=1", headers=_headers(token), timeout=15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    if not data:
        return None
    c = data[0]
    return {
        "sha": c["id"],
        "date": c["committed_date"],
        "message": c["title"][:200],
        "url": c.get("web_url"),
    }
