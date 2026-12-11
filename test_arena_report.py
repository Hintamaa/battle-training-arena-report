import unittest

from arena_report import markdown, public_link, summarize


class ArenaReportTests(unittest.TestCase):
    def setUp(self):
        self.series = {
            "id": "m_1", "ladder": "public", "status": "done",
            "finished_at": 1760000000000, "winner": 1,
            "a": {"bot": "rival"}, "b": {"bot": "runner"},
            "watch_url": "https://battle.training/watch/1",
            "replay_url": "https://api.battle.training/api/replays/m_1.jsonl",
        }
        self.bot = {
            "name": "runner",
            "versions": [{"active": False}, {"active": True, "label": "v1", "rating": 1100}],
            "matches": [self.series],
        }

    def test_completed_public_series_are_deduplicated_and_ordered(self):
        later = dict(self.series, id="m_2", winner=None, finished_at=1760000001000)
        self.bot["matches"] += [self.series, later, dict(later, id="cup", ladder="cup"),
                                dict(later, id="pending", status="queued")]
        rows = summarize(self.bot, 2)["recent_series"]
        self.assertEqual([(r["id"], r["result"]) for r in rows], [("m_2", "draw"), ("m_1", "win")])

    def test_nonofficial_or_unsafe_links_are_removed(self):
        for url in ("http://battle.training/a", "https://battle.training@invalid/a",
                    "https://battle.training/x|\n[a]", "https://battle.training/x_(a)"):
            self.assertIsNone(public_link(url, "battle.training"))

    def test_markdown_links_to_official_replay(self):
        report = {"bot": summarize(self.bot, 3), "comparison": None, "retrieved_at": "2026-12-11 UTC"}
        output = markdown(report)
        self.assertIn("[JSONL](<https://api.battle.training/api/replays/m_1.jsonl>)", output)
        self.assertIn("battle.training/data", output)

    def test_no_active_version_is_an_error(self):
        self.bot["versions"] = []
        with self.assertRaisesRegex(ValueError, "no active rated version"):
            summarize(self.bot, 3)
