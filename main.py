import hashlib
import html
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import bot
import config
import db
from sources import detect_source, github, gitlab



def fmt_date(iso: str) -> str:
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%d-%m-%Y")
    except Exception:
        return iso[:10]

def check_workflow_update(conn):
    wf = Path(".github/workflows/watch.yml")
    if not wf.exists():
        return
    h = hashlib.sha256(wf.read_bytes()).hexdigest()
    last = db.get_workflow_hash(conn)
    if last is None:
        db.set_workflow_hash(conn, h)
        return
    if h != last:
        bot.send("⏰ <b>Workflow actualizado</b>\nSe actualizó el workflow, nada por ahora.")
        db.set_workflow_hash(conn, h)

TRIGGER = os.environ.get("TRIGGER", "cron")
SOURCES = {"github": github, "gitlab": gitlab}

def md_to_tg_html(text: str) -> str:
    """Convierte Markdown básico a HTML que Telegram entiende."""
    text = html.escape(text)

    # [texto](url) -> <a href="url">texto</a>
    text = re.sub(r'\[([^\]]+)\]\((https?://[^\)]+)\)', r'<a href="\2">\1</a>', text)

    # **negrita** -> <b>negrita</b>
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)

    # *cursiva* -> <i>cursiva</i> (solo si no es lista)
    text = re.sub(r'(?<!\*)\*(?!\s)([^*\n]+?)\*(?!\*)', r'<i>\1</i>', text)

    # `código` -> <code>código</code>
    text = re.sub(r'`([^`\n]+)`', r'<code>\1</code>', text)

    # ## Título -> <b>Título</b>
    text = re.sub(r'^#{1,6}\s*(.+)$', r'<b>\1</b>', text, flags=re.MULTILINE)

    # listas "- item" -> "• item"
    text = re.sub(r'^-\s+', '• ', text, flags=re.MULTILINE)

    return text

def format_release(name: str, source: str, rel: dict) -> str:
    lines = [
        f"📦 <b>{html.escape(name)}</b>",
        f"SOURCE: {source.capitalize()}",
        f"TYPE: new release",
    ]
    if rel.get("date"):
        lines.append(f"📅 {fmt_date(rel['date'])}")
    if rel.get("tag"):
        lines.append(f"🏷️ {html.escape(str(rel['tag']))}")
    if rel.get("body"):
        body = md_to_tg_html(rel["body"])
        # Telegram limita a 4096 chars por mensaje; dejamos margen
        if len(body) > 3000:
            body = body[:3000].rsplit(" ", 1)[0] + "…"
        lines.append(f"📝 {body}")
    if rel.get("url"):
        lines.append(f'<a href="{html.escape(rel["url"])}">Ver release</a>')
    return "\n".join(lines)

def format_commit(name: str, source: str, c: dict) -> str:
    lines = [
        f"📦 <b>{html.escape(name)}</b>",
        f"SOURCE: {source.capitalize()}",
        f"TYPE: new commit",
    ]
    if c.get("date"):
        lines.append(f"📅 {fmt_date(c['date'])}")
    lines.append(f"💬 {md_to_tg_html(c['message'])}")
    if c.get("url"):
        lines.append(f'<a href="{html.escape(c["url"])}">Ver commit</a>')
    return "\n".join(lines)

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
                    bot.send(f"✅ Agregado: {html.escape(name)} ({src})")
                else:
                    bot.send(f"❌ URL no reconocida: {html.escape(arg)}")
            elif cmd == "/remove" and arg:
                if db.remove_repo(conn, arg):
                    bot.send(f"🗑️ Removido: {html.escape(arg)}")
                else:
                    bot.send(f"❌ No encontré: {html.escape(arg)}")
            elif cmd == "/list":
                rows = db.list_repos(conn)
                if not rows:
                    bot.send("No hay repos seguidos.")
                else:
                    lines = ["<b>Repos seguidos:</b>"]
                    for url, src, name, rel, com, wc in rows:
                        lines.append(
                            f"• {html.escape(name)} ({src}) — release: {html.escape(rel or '—')} — commits: {'on' if wc else 'off'}"
                        )
                    bot.send("\n".join(lines))
            elif cmd == "/commits" and arg:
                parts2 = arg.split()
                if len(parts2) == 2 and parts2[1].lower() in ("on", "off"):
                    url, state = parts2
                    db.set_watch_commits(conn, url, state.lower() == "on")
                    bot.send(f"🔁 Commits para {html.escape(url)}: {state.lower()}")
                else:
                    bot.send("Uso: /commits &lt;url&gt; on|off")
            elif cmd == "/status":
                rows = db.list_repos(conn)
                bot.send(
                    f"🟢 Activo. Repos: {len(rows)}. Última corrida: {datetime.now(timezone.utc).isoformat()}"
                )
        conn.execute("INSERT OR IGNORE INTO processed_messages (update_id) VALUES (?)", (uid,))
        conn.commit()

def poll_repos(conn):
    had_news = False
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
            had_news = True
        if watch_commits:
            try:
                c = mod.latest_commit(slug, config.GITHUB_TOKEN if source == "github" else None)
            except Exception as e:
                print(f"[{name}] error commit: {e}", file=sys.stderr)
                c = None
            if c and c["sha"] != last_commit:
                bot.send(format_commit(name, source, c))
                db.update_commit(conn, url, c["sha"])
                had_news = True
    return had_news

def main():
    conn = db.init_db()
    if TRIGGER == "telegram":
        process_telegram_commands(conn)
    else:
        check_workflow_update(conn)
        process_telegram_commands(conn)
        had_news = poll_repos(conn)
        now = datetime.now(ZoneInfo("America/Santiago"))
        if now.hour in (12, 15, 18, 21) and not had_news:
            bot.send("⏰ <b>Workflow ejecutado</b>\nSin novedades por ahora.")
    conn.close()

if __name__ == "__main__":
    main()
