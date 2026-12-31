import httpx
import config

def _safe_post(url: str, **kwargs):
    try:
        r = httpx.post(url, **kwargs)
        r.raise_for_status()
        return r
    except httpx.HTTPStatusError as e:
        # No exponer el token en los logs
        print(f"Telegram error: status {e.response.status_code}")
        raise SystemExit(1)

def send(text: str):
    _safe_post(
        f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendMessage",
        json={"chat_id": config.TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=15,
    )

def get_updates(offset: int | None = None) -> list[dict]:
    params = {"timeout": 0, "allowed_updates": ["message"]}
    if offset is not None:
        params["offset"] = offset
    try:
        r = httpx.get(
            f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/getUpdates",
            params=params,
            timeout=15,
        )
        r.raise_for_status()
        return r.json().get("result", [])
    except httpx.HTTPStatusError as e:
        print(f"Telegram getUpdates error: status {e.response.status_code}")
        return []
