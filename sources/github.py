import httpx

API = "https://api.github.com"

def _headers(token: str | None) -> dict:
    h = {"Accept": "application/vnd.github+json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h

def latest_release(slug: str, token: str | None) -> dict | None:
    r = httpx.get(f"{API}/repos/{slug}/releases/latest", headers=_headers(token), timeout=15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    return {
        "tag": data.get("tag_name") or data.get("id"),
        "date": data.get("published_at") or data.get("created_at"),
        "body": (data.get("body") or "")[:1500],
        "url": data.get("html_url"),
    }

def latest_commit(slug: str, token: str | None) -> dict | None:
    r = httpx.get(f"{API}/repos/{slug}/commits?per_page=1", headers=_headers(token), timeout=15)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    if not data:
        return None
    c = data[0]
    return {
        "sha": c["sha"],
        "date": c["commit"]["committer"]["date"],
        "message": c["commit"]["message"].splitlines()[0][:200],
        "url": c.get("html_url"),
    }
