# repo_ultravisor

A personal Telegram bot that watches Switch ports and homebrew repositories on GitHub and GitLab, and notifies when a new release or commit appears.

Runs for free on GitHub Actions every hour. No server required.

## Features

- Monitors GitHub and GitLab repositories.
- Notifies on new releases (tag, date, description, link).
- Optional commit notifications per repository.
- Commands via Telegram: `/add`, `/remove`, `/list`, `/commits`, `/status`.
- Markdown to Telegram HTML conversion for clean release notes.

## How it works

1. GitHub Actions runs `main.py` every hour.
2. The script reads the repository list from `state.db`.
3. It queries the GitHub/GitLab API for the latest release (and commit, if enabled).
4. New items are sent to Telegram as formatted messages.
5. Updated state is committed back to the repository.

## Setup

1. Create a Telegram bot with @BotFather and get its token.
2. Get your Telegram chat ID.
3. Fork or clone this repository.
4. Add repository secrets in GitHub:
   - `TELEGRAM_TOKEN`
   - `TELEGRAM_CHAT_ID`
5. Enable Actions with read and write permissions.
6. Run the workflow manually once, then let the hourly schedule do the rest.

## Commands

| Command | Description |
|---|---|
| `/add <url>` | Add a GitHub or GitLab repository |
| `/remove <url>` | Remove a repository |
| `/list` | List followed repositories |
| `/commits <url> on\|off` | Enable or disable commit notifications for a repository |
| `/status` | Show bot status |

## Files

- `main.py` — polling and message formatting
- `bot.py` — Telegram API client
- `db.py` — SQLite state
- `sources/github.py`, `sources/gitlab.py` — API clients
- `config.py` — environment configuration
- `state.db` — persisted state (committed by the workflow)

## License

Personal project. No warranty.
