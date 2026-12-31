import sys
from datetime import datetime, timezone

import bot
import config
import db
from sources import detect_source, github, gitlab

SOURCES = {"github": github, "gitlab": gitlab}

def format_release(name: str, source: str, rel: dict) -> str:
    lines = [
        f"📦 <b>{name}</b>",
        f"SOURCE: {source.capitalize()}",
        f"TYPE: new release",
    ]
    if rel.get("date"):
        lines.append(f"📅 {rel['date'][:10]}")
    if rel.get("tag"):
        lines.append(f"🏷️ {rel['tag']}")
    if rel.get("body"):
        lines.append(f"📝 {rel['body']}")
    if rel.get("url"):
        lines.append(rel["url"])
    return "\n".join(lines)

def format_commit(name: str, source: str, c: dict) -> str:
    return "\n".join([
        f"📦 <b>{name}</b>",
        f"SOURCE: {source.capitalize()}",
        f"TYPE: new commit",
        f"📅 {c['date'][:10] if c.get('date') else ''}",
        f"💬 {c['message']}",
        c.get("url") or "",
    ])

def process_telegram_commands(conn):
    last_id = None
    row = conn.execute("SELECT MAX(update_id) FROM processed_messages").fetchone()
    if row and row[0] is not None:
        last_id = row[0]
    updates = bot.get_updates(offset=last_id + 1 if last_id else None)
    for u in updates:
        uid = u["update_id"]
        if u.get("message") and u["message"].get("text"):
            text = u["message"]["text"].strip()
            parts = text.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            if cmd == "/add" and arg:
                det = detect_source(arg)
                if det:
                    src, slug, name = det
                    db.add_repo(conn, arg, src, name)
                    bot.send(f"✅ Agregado: {name} ({src})")
                else:
                    bot.send(f"❌ URL no reconocida: {arg}")
            elif cmd == "/remove" and arg:
                if db.remove_repo(conn, arg):
                    bot.send(f"🗑️ Removido: {arg}")
                else:
                    bot.send(f"❌ No encontré: {arg}")
            elif cmd == "/list":
                rows = db.list_repos(conn)
                if not rows:
                    bot.send("No hay repos seguidos.")
                else:
                    lines = ["<b>Repos seguidos:</b>"]
                    for url, src, name, rel, com, wc in rows:
                        lines.append(f"• {name} ({src}) — release: {rel or '—'} — commits: {'on' if wc else 'off'}")
                    bot.send("\n".join(lines))
            elif cmd == "/commits" and arg:
                parts2 = arg.split()
                if len(parts2) == 2 and parts2[1].lower() in ("on", "off"):
                    url, state = parts2
                    db.set_watch_commits(conn, url, state.lower() == "on")
                    bot.send(f"🔁 Commits para {url}: {state.lower()}")
                else:
                    bot.send("Uso: /commits <url> on|off")
            elif cmd == "/status":
                rows = db.list_repos(conn)
                bot.send(f"🟢 Activo. Repos: {len(rows)}. Última corrida: {datetime.now(timezone.utc).isoformat()}")
        conn.execute("INSERT OR IGNORE INTO processed_messages (update_id) VALUES (?)", (uid,))
        conn.commit()

def poll_repos(conn):
    for url, source, name, last_rel, last_commit, watch_commits in db.get_repos(conn):
        mod = SOURCES[source]
        slug = url.split("://")[-1].split("/", 1)[-1].rstrip("/")
        try:
            rel = mod.latest_release(slug, config.GITHUB_TOKEN if source == "github" else None)
        except Exception as e:
            print(f"[{name}] error release: {e}", file=sys.stderr)
            rel = None
        if rel and rel["tag"] != last_rel:
            bot.send(format_release(name, source, rel))
            db.update_release(conn, url, rel["tag"], rel.get("date") or "")
        if watch_commits:
            try:
                c = mod.latest_commit(slug, config.GITHUB_TOKEN if source == "github" else None)
            except Exception as e:
                print(f"[{name}] error commit: {e}", file=sys.stderr)
                c = None
            if c and c["sha"] != last_commit:
                bot.send(format_commit(name, source, c))
                db.update_commit(conn, url, c["sha"])

def main():
    conn = db.init_db()
    process_telegram_commands(conn)
    poll_repos(conn)
    conn.close()

if __name__ == "__main__":
    main()
