# Arena Report

A dependency-free CLI and GitHub Actions example for sharing recent public Armor ladder results from [battle.training](https://battle.training/). Uses the official public API with read-only requests. Requires Python 3.10+ and no account or API key. Developed with OpenAI Codex.

```sh
python arena_report.py house-starter --compare orbit-relay --limit 5
python arena_report.py house-starter --format json > report.json
```

Markdown is suitable for a GitHub job summary. Copy the included workflow to your own project and run it manually with your bot name. The workflow uses a read-only repository token for checkout. Reports describe bots and their public ladder results. The arena only returns recent series, and this tool does not extrapolate totals from them. Ratings are snapshots for the active version. A two-game set counts once in the recent series table. The viewer and downloadable replay belong to battle.training. Data attribution and retrieval time are included in each report.

Run `python -m unittest -v` for fixture tests. No network is needed for those tests.
