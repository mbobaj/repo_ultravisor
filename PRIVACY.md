# Privacy Policy — repo_ultravisor

This bot is a personal-use Telegram bot. It does not collect, store, or share personal data.

## What it stores

- Public repository URLs added via `/add`.
- The last release tag and last commit SHA seen for each repository.
- Telegram update IDs already processed, to avoid duplicate replies.
- The bot token and chat ID are kept as encrypted GitHub Actions secrets and are never written to the repository.

## Where it lives

- State is stored in a SQLite file (`state.db`) committed to a public GitHub repository.
- That file contains no tokens, no chat IDs, no message content, and no personal information.
- Logs exist only for the duration of each GitHub Actions run.

## What it does not do

- It does not store message content beyond parsing `/add`, `/remove`, `/list`, `/commits` and `/status`.
- It does not share data with third parties.
- It does not use analytics, tracking or advertising.

## Contact

- Owner: https://github.com/mbobaj/repo_ultravisor
