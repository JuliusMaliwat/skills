import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "discover" / "scripts"))
import json
import tempfile
from contextlib import redirect_stdout
from io import StringIO
import time
import unittest
import urllib.error
from datetime import datetime, timezone
from unittest import mock

import fetch

HOT = """## Rising this week

| # | Skill | What it does | Stars | 7 days |
|--:|---|---|--:|--:|
| 1 | [Aaryan1524/Visualize](https://hotskills.dev/skill/aaryan1524-visualize/) <sub>[GitHub](https://github.com/Aaryan1524/Visualize)</sub> | Build visual explanations | 1.3k | +576.9% |

## New this month

| Skill | What it does | Stars | 24 hours |
|---|---|--:|--:|
| [boracomet/go-anything](https://hotskills.dev/skill/boracomet-go-anything/) <sub>[GitHub](https://github.com/boracomet/go-anything)</sub> | Rewrite your app in Go | 161 | +143.9% |

## Most starred

| 1 | [x/y](https://hotskills.dev/skill/x-y/) <sub>[GitHub](https://github.com/x/y)</sub> | ignored | 9k | +1% |
"""

RSS = """<rss><channel>
<item><title>Fresh</title><link>https://example.com/fresh/?utm_source=rss</link><pubDate>Mon, 07 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Old</title><link>https://example.com/old</link><pubDate>Mon, 01 Jun 2026 10:00:00 +0000</pubDate></item>
</channel></rss>"""

ATOM = """<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Video</title><link rel="alternate" href="https://www.youtube.com/watch?v=abc"/><published>2026-12-07T08:00:00+00:00</published></entry>
</feed>"""

SINCE = datetime(2026, 12, 5, tzinfo=timezone.utc)


class Parsers(unittest.TestCase):
    def test_hotskills_reads_rising_and_new_only(self):
        items = fetch.parse_hotskills(HOT)
        self.assertEqual([i["url"] for i in items], ["https://github.com/aaryan1524/visualize", "https://github.com/boracomet/go-anything"])
        self.assertIn("+576.9%", items[0]["signal"])

    def test_skills_sh_one_item_per_repo_skipping_assets(self):
        html = '<link href="/_next/static/a/b.css"/><a href="/site/kit.surge.sh/x"></a><a href="/vercel-labs/skills/find-skills"></a><a href="/vercel-labs/skills/other"></a><a href="/a/b/c"></a>'
        items = fetch.parse_skills_sh(html)
        self.assertEqual([i["url"] for i in items], ["https://github.com/vercel-labs/skills", "https://github.com/a/b"])
        self.assertEqual(items[1]["signal"], "hot no. 2")

    def test_rss_keeps_recent_and_strips_tracking(self):
        items = fetch.parse_feed(RSS, "X", SINCE)
        self.assertEqual([i["url"] for i in items], ["https://example.com/fresh"])

    def test_atom_youtube(self):
        items = fetch.parse_feed(ATOM, "A channel", SINCE)
        self.assertEqual(items[0]["url"], "https://youtube.com/watch?v=abc")

    def test_hn_falls_back_to_discussion(self):
        text = json.dumps({"hits": [{"objectID": "1", "title": "Ask HN", "url": None, "points": 200, "created_at": "2026-12-07T10:00:00Z"}]})
        self.assertEqual(fetch.parse_hn(text)[0]["url"], "https://news.ycombinator.com/item?id=1")

    def test_changelog_latest_versions_with_their_release(self):
        md = "# Changelog\n\n" + "".join(f"## 2.1.{n}\n\n- Change {n}\n\n" for n in range(9, 0, -1))
        items = fetch.parse_changelog(md)
        self.assertEqual([i["title"] for i in items], ["Claude Code 2.1.9", "Claude Code 2.1.8", "Claude Code 2.1.7"])
        self.assertEqual(items[0]["url"], "https://github.com/anthropics/claude-code/releases/tag/v2.1.9")
        self.assertEqual(items[0]["description"], "- Change 9")


def post(id, score, **extra):
    return {"id": id, "title": id, "score": score, "num_comments": 1, "created_utc": 1796700000, "url": "", **extra}


def overloaded(code=422):
    return urllib.error.HTTPError("u", code, "Timeout. Maybe slow down a bit", {}, None)


@mock.patch("fetch.time.sleep")
class Reddit(unittest.TestCase):
    def read(self, answers):
        with mock.patch("fetch.get", side_effect=[a if isinstance(a, Exception) else json.dumps({"data": a}) for a in answers]) as get:
            return fetch.read_subreddit("programming", SINCE, time.monotonic() + 60), get

    def test_votes_comments_and_ratio_to_the_subreddit_average(self, _):
        items, _ = self.read([[post("low", 1), post("top", 55), post("mid", 4)]])
        self.assertEqual([i["title"] for i in items], ["top"])
        self.assertEqual(items[0]["signal"], "55 votes, 1 comments, 2.8 times the r/programming average")

    def test_links_the_article_and_keeps_the_discussion(self, _):
        items, _ = self.read([[post("a", 9, url="https://example.com/x"), post("b", 8, url="https://i.redd.it/y.png"),
                               post("gone", 9, selftext="[removed]"), post("c", 0), post("d", 0)]])
        self.assertEqual([i["url"] for i in items], ["https://example.com/x", "https://reddit.com/r/programming/comments/b"])
        self.assertEqual(items[0]["discussion"], "https://www.reddit.com/r/programming/comments/a")

    def test_scrolls_until_the_window_is_covered(self, _):
        items, get = self.read([[post(str(n), 1) for n in range(100)], [post("older", 50)]])
        self.assertEqual([i["title"] for i in items], ["older"])
        self.assertIn("before=1796700000", get.call_args[0][0])

    def test_waits_and_retries_when_overloaded(self, sleep):
        items, _ = self.read([overloaded(), TimeoutError(), [post("a", 3), post("b", 0)]])
        self.assertEqual(len(items), 1)
        self.assertIn(mock.call(10), sleep.mock_calls)

    def test_gives_up_after_the_last_try_or_on_a_wrong_request(self, _):
        with self.assertRaises(urllib.error.HTTPError):
            self.read([overloaded()] * 4)
        with self.assertRaises(urllib.error.HTTPError):
            self.read([overloaded(400), []])

    def test_stops_at_the_deadline(self, _):
        with self.assertRaises(TimeoutError), mock.patch("fetch.get") as get:
            fetch.read_subreddit("programming", SINCE, time.monotonic() - 1)
        get.assert_not_called()


class Sources(unittest.TestCase):
    MD = """# Sources

## Aggregators
- Hacker News
- Nope

## Feeds
- A blog: https://example.com/feed (weekly)

## Subreddits
- r/ClaudeAI

## Newsletters
- news@example.com
"""

    def test_reads_the_three_sections_the_script_owns(self):
        listed = fetch.parse_sources(self.MD)
        self.assertEqual(listed["feeds"], ["A blog: https://example.com/feed"])
        names = [n for n, _ in fetch.sources(listed, SINCE)]
        self.assertEqual(names, ["Hacker News", "Nope", "A blog", "r/ClaudeAI"])

    def test_an_unknown_aggregator_is_an_error_not_a_crash(self):
        read = dict(fetch.sources(fetch.parse_sources(self.MD), SINCE))["Nope"]
        with self.assertRaisesRegex(ValueError, "unknown aggregator"):
            read()

    def test_main_writes_candidates_and_seen(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("fetch.Path.cwd", return_value=Path(d)):
            (Path(d) / "SOURCES.md").write_text("## Feeds\n- A: https://example.com/feed\n", encoding="utf-8")
            with mock.patch("fetch.get", return_value=RSS), mock.patch("fetch.WINDOW", fetch.timedelta(days=36500)), redirect_stdout(StringIO()):
                self.assertEqual(fetch.main([]), 0)
            out = json.loads((Path(d) / "candidates.json").read_text(encoding="utf-8"))
            self.assertEqual([c["url"] for c in out["candidates"]], ["https://example.com/fresh", "https://example.com/old"])
            fetch.main(["--seen", "https://www.example.com/fresh/"])
            self.assertEqual((Path(d) / "state" / "seen.txt").read_text(encoding="utf-8"), "https://example.com/fresh\n")


class Dedup(unittest.TestCase):
    def test_canonical_spellings_meet(self):
        self.assertEqual(fetch.canonical("http://www.GitHub.com/Foo/Bar/#x"), fetch.canonical("https://github.com/foo/bar"))

    def test_drops_seen_and_repeats(self):
        a = fetch.item("A", "https://github.com/a/a", "s", "")
        b = fetch.item("B", "https://github.com/b/b", "s", "")
        again = fetch.item("B again", "https://github.com/B/B/", "t", "")
        self.assertEqual(fetch.dedup([a, b, again], {fetch.canonical("https://github.com/a/a")}), [b])


if __name__ == "__main__":
    unittest.main()
