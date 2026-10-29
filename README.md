# lpzg-bot

Collect Leipzig event announcements from public sources, review the result, and publish accessible
Telegram digests from one local command-line application.

> Project status: pre-alpha refactoring. The current interactive script works for its maintainer,
> but there is no stable public release yet. Do not use the main-channel publishing actions without
> first checking the generated messages in a testing channel.

## Why this project exists

`lpzg-bot` is both a real tool and an engineering project. Its product goal is a small,
low-cognitive-load interface. Its internal goal is a dependable modular architecture with explicit
data contracts, deterministic parser tests, safe publication workflows, and useful failure reports.

The project deliberately stays a single local-first application. It does not need microservices, a
web framework, or a plugin ecosystem to prove that it is production-minded.

## Current capabilities

- collect announcements from Planlos, Sachsenpunk, and Songkick;
- limit collection to a configured date window;
- render Telegram HTML;
- save messages locally or send them to testing and main Telegram channels;
- edit the local JSON configuration through an interactive menu.

The current implementation still has known architectural and UX limitations. In particular,
starting `main.py` writes the nearest Monday to `start_date`, and collection may move the date
forward. The planned workflow makes these state changes explicit and keeps preview operations pure.

## Run the current development version

Requirements:

- Python 3.14 for the current codebase;
- [uv](https://docs.astral.sh/uv/) for the environment and dependencies.

Install dependencies:

```bash
uv sync
```

Create a local `config.json` using non-secret values first:

```json
{
  "bot_token": "000000000:replace-me",
  "channel_id": "-1000000000000",
  "testing_channel_id": "-1000000000001",
  "start_date": "2026-08-31",
  "move_start_date_week_forward_after_parsing": false,
  "days_limit": 7
}
```

The values above are placeholders. Never commit a real Telegram token, channel configuration,
generated messages, or operational logs.

Run the application:

```bash
uv run python main.py
```

