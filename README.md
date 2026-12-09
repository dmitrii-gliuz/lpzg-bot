# lpzg-bot

Leipzig event listings, collected from public sites and posted to Telegram as daily digests.

> [!NOTE]
> **Pre-alpha.** This is a working personal tool that is partway through a refactor. It has no
> stable release and no automated tests yet. Check the output in a testing channel before you
> post to the main one.

## The idea

Leipzig concert and event listings are spread across several sites. `lpzg-bot` collects a week of
them, groups the events by day and source, and turns each day into one Telegram post, all from a
local command line.

The goal is a small local tool that you can rely on. Previews should change nothing, each post
should be published once, and a source that fails should show up as a failure, not as "no events".

## What it does today

- **Sources:** [Planlos Leipzig](https://www.planlos-leipzig.org/),
  [Sachsenpunk](https://sachsenpunk.de/dates/) and
  [Songkick](https://www.songkick.com/metro-areas/28528-germany-leipzig).
- **Date window:** from `start_date`, for `days_limit` days.
- **Output:** one Telegram HTML message per day, with a section for each source.
- **Delivery:** the messages can be saved to `tg_messages/` for review, sent from there, or sent
  straight to the testing or main channel through the Telegram Bot API.
- **Interface:** an interactive numbered menu that asks for confirmation before each action. It
  also edits the configuration.

Built with Python 3.14, `requests` and Beautiful Soup. The log is written to `lpzg.log`.

## Quick start

You need [uv](https://docs.astral.sh/uv/) and Python 3.14.

```bash
uv sync
```

Create `config.json` in the project root. The values below are placeholders. The file is
git-ignored; never commit a real token.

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

```bash
uv run python main.py
```

After `uv sync` you can also start the app with `./run.sh` on Linux or macOS, or `run.bat` on
Windows.

## Known limitations

- Starting the app overwrites `start_date` with the nearest Monday, today or later.
- With `move_start_date_week_forward_after_parsing` on, the **Parse websites and send messages
  directly to the MAIN channel** action moves `start_date` one week forward.
- A source that fails can look the same as a source with no events.
- Posting from files sends everything in `tg_messages/`, including files for earlier dates.

## Roadmap

These are plans, not finished features. Command names and the order of the work may change.

**v0.1: a solid base.** The current workflow stays the same, but it becomes testable and
reproducible:

- an installable package with its own console command;
- tests for dates, configuration, rendering and parsers;
- CI;
- no hidden side effects on import or at startup;
- configuration that is saved safely.

**v0.2: a public preview.** Someone else can install and try the tool without reading the code:

- `lpzg init`, `lpzg preview`, `lpzg config validate` and `lpzg source status`;
- one event model for all sources, where each source reports `ok`, `degraded` or `failed`;
- parsers tested against saved HTML;
- German dates parsed the same way on any system locale;
- plain, no-color and JSON output, full keyboard control, and the bot token never shown.

**v0.3: safe publishing.** Nothing is posted that you haven't seen first:

- `lpzg plan` shows exactly what will be sent;
- `lpzg apply` sends only that plan, and you type a confirmation before anything goes to the main
  channel;
- a record of every delivery is kept in SQLite, so running the same plan again never posts twice;
- `start_date` moves forward only after a fully successful run;
- if a run fails partway, the tool shows what was sent and how to recover.

**v0.4: keeping posts current.** Events are tracked from run to run:

- a published post is edited when its event is moved or cancelled;
- an event that seems to be gone is removed only after it is missing from several fetches in a
  row, not after one bad one;
- a history of each source's health;
- possibly ICS calendar feeds as a source.

**v1.0: a stable release.**

- commands and configuration that stay compatible, with migrations between versions;
- a release on PyPI;
- CI on every supported OS and Python version;
- accessibility and security reviews;
- full user documentation.

**Later, only if people need it:** more sources, such as JSON-LD and ICS feeds; delivery channels
other than Telegram; and instructions for running the tool on a server.
