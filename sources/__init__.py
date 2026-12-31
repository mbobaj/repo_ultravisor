from . import github, gitlab

def detect_source(url: str) -> tuple[str, str, str] | None:
    u = url.rstrip("/")
    if "github.com/" in u:
        parts = u.split("github.com/")[-1].split("/")
        if len(parts) >= 2:
            return ("github", f"{parts[0]}/{parts[1]}", parts[1])
    if "gitlab.com/" in u:
        parts = u.split("gitlab.com/")[-1].split("/")
        if len(parts) >= 2:
            return ("gitlab", "/".join(parts[:2]), parts[1])
    return None
