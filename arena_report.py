"""Produce a Markdown or JSON report from the public battle.training Armor API."""

import argparse
from datetime import datetime, timezone
import json
import re
import sys
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

API = "https://api.battle.training/api/bots/"
SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}", re.ASCII)


def bot_name(value):
    if not SLUG.fullmatch(value):
        raise argparse.ArgumentTypeError("expected a lowercase bot slug")
    return value


def public_link(value, host):
    """Keep only HTTPS links to the expected public service."""
    if not isinstance(value, str) or re.search(r"[\s<>()]", value):
        return None
    parts = urlsplit(value)
    return value if parts.scheme == "https" and parts.netloc == host else None


def get_bot(name):
    with urlopen(API + name, timeout=15) as response:
        payload = response.read(4_000_001)
    if len(payload) > 4_000_000:
        raise ValueError(f"{name}: response exceeds 4 MB")
    data = json.loads(payload)
    if data["name"] != name or data["theater"] != "armor":
        raise ValueError(f"{name}: expected an Armor bot")
    return data


def summarize(data, limit):
    active = next((version for version in data["versions"] if version["active"]), None)
    if active is None or type(active["rating"]) is not int:
        raise ValueError(f"{data['name']}: no active rated version")
    recent = {}
    for match in data["matches"]:
        if match["ladder"] != "public" or match["status"] != "done":
            continue
        index = 0 if match["a"]["bot"] == data["name"] else 1
        if match[("a", "b")[index]]["bot"] != data["name"]:
            continue
        opponent = match[("b", "a")[index]]["bot"]
        winner = match["winner"]
        recent[match["id"]] = {
            "id": match["id"],
            "finished_at": match["finished_at"],
            "opponent": opponent,
            "result": "draw" if winner is None else "win" if winner == index else "loss",
            "watch": public_link(match.get("watch_url"), "battle.training"),
            "replay": public_link(match.get("replay_url"), "api.battle.training"),
        }
    return {
        "name": data["name"],
        "active_version": active["label"],
        "rating": active["rating"],
        "recent_series": sorted(recent.values(), key=lambda row: row["finished_at"], reverse=True)[:limit],
    }


def cell(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("[", "&#91;").replace("]", "&#93;").replace("\n", " ").replace("\r", " ")


def markdown(report):
    bot = report["bot"]
    lines = ["# battle.training Armor report", "",
             f"**{cell(bot['name'])}** · version {cell(bot['active_version'])} · rating **{bot['rating']}**"]
    if report["comparison"]:
        other = report["comparison"]
        lines.append(f"Compared with **{cell(other['name'])}** ({other['rating']}): {report['rating_difference']:+d} points.")
    lines.extend(["", "| UTC | Opponent | Result | Replay |", "| --- | --- | --- | --- |"])
    for row in bot["recent_series"]:
        when = datetime.fromtimestamp(row["finished_at"] / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")
        links = [f"[{label}](<{row[key]}>)" for key, label in (("watch", "Watch"), ("replay", "JSONL")) if row[key]]
        lines.append(f"| {when} | {cell(row['opponent'])} | {row['result']} | {' · '.join(links)} |")
    if not bot["recent_series"]:
        lines.append("| — | — | No recent completed public series | — |")
    lines.extend(["", f"Data: [battle.training](https://battle.training/data) · retrieved {report['retrieved_at']}"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bot", type=bot_name)
    parser.add_argument("--compare", type=bot_name)
    parser.add_argument("--limit", type=int, default=10, choices=range(1, 51), metavar="1–50")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args()
    try:
        bot = summarize(get_bot(args.bot), args.limit)
        comparison = summarize(get_bot(args.compare), 0) if args.compare else None
        report = {"source": "https://battle.training/data",
                  "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "bot": bot, "comparison": comparison,
                  "rating_difference": bot["rating"] - comparison["rating"] if comparison else None}
        print(markdown(report) if args.format == "markdown" else json.dumps(report, indent=2))
    except (URLError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"arena-report: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
