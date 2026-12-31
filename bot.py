import httpx
import config

def send(text: str):
    httpx.post(
        f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendMessage",
        json={"chat_id": config.TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=15,
    ).raise_for_status()

def get_updates(offset: int | None = None) -> list[dict]:
    params = {"timeout": 0, "allowed_updates": ["message"]}
    if offset is not None:
        params["offset"] = offset
    r = httpx.get(
        f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/getUpdates",
        params=params,
        timeout=15,
    )
    r.raise_for_status()
    return r.json().get("result", [])
