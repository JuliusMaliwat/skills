"""Reads the sources listed in the workspace's SOURCES.md and writes candidates.json there.

Run it from the workspace. Feeds, subreddits and aggregators are read here; pages and newsletters in SOURCES.md are read by
the agent (RUN.md). Standard library only, so a cloud run needs no install. A source that fails is recorded in "errors" and
the others go on; the run exits 1 only when every source failed. `--seen <url> ...` appends canonical URLs to state/seen.txt.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

UA = "Mozilla/5.0 (compatible; discover-plugin/1.0)"
WINDOW = timedelta(days=3)  # feeds newer than this; seen.txt removes repeats
HN_MIN_POINTS = 150
SKILLS_SH_TOP = 30
CHANGELOG_VERSIONS = 3  # the changelog has no dates: the latest ones, seen.txt removes repeats
REDDIT_TOP = 10  # per subreddit, only posts above its average
REDDIT_PAUSE = 1.5  # seconds between two requests: Arctic Shift answers 422 when it is overloaded
REDDIT_WAITS = (5, 10, 20)  # seconds before each new try
REDDIT_BUDGET = 300  # seconds for all the subreddits, so a dead archive cannot delay the email

CHANGELOG = "https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md"
ARCTIC = "https://arctic-shift.photon-reddit.com/api/posts/search?"
HOTSKILLS = "https://raw.githubusercontent.com/hotskillsdev/awesome-agent-skills/main/README.md"
SKILLS_SH = "https://skills.sh/hot"  # /trending is all /site/ copies since December 2026
HN = "https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=200&numericFilters=points%3E{points},created_at_i%3E{since}"

ATOM = "{http://www.w3.org/2005/Atom}"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def canonical(url):
    """One spelling per page: https, lowercase host, no tracking query, no fragment, no trailing slash."""
    p = urllib.parse.urlsplit(url.strip())
    host = p.netloc.lower().removeprefix("www.")
    path = p.path.rstrip("/")
    if host == "github.com":
        path = path.lower()
    query = urllib.parse.urlencode(
        [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.startswith("utm_") and k not in ("ref", "source")]
    )
    return urllib.parse.urlunsplit(("https", host, path, query, ""))


def item(title, url, source, signal, date=None, **extra):
    return {"title": title.strip(), "url": canonical(url), "source": source, "signal": signal, "date": date, **extra}


HOT_ROW = re.compile(
    r"^\|(?:\s*\d+\s*\|)?\s*\[(?P<name>[^\]]+)\]\([^)]*\)\s*<sub>\[GitHub\]\((?P<gh>[^)]+)\)</sub>\s*\|"
    r"\s*(?P<desc>.*?)\s*\|\s*(?P<stars>[^|]+?)\s*\|\s*(?P<growth>[^|]+?)\s*\|\s*$"
)


def parse_hotskills(md):
    out, section = [], None
    for line in md.splitlines():
        if line.startswith("## "):
            section = {"## Rising this week": "star growth in 7 days", "## New this month": "new this month, growth in 24 hours"}.get(line.strip())
            continue
        m = section and HOT_ROW.match(line)
        if m:
            out.append(item(m["name"], m["gh"], "hotskills.dev", f"{section} {m['growth']}, {m['stars']} stars", description=m["desc"]))
    return out


SKILL_LINK = re.compile(r'href="/([\w.-]+)/([\w.-]+)/([\w.:-]+)"')


def parse_skills_sh(html):
    out, repos = [], set()
    for owner, repo, skill in SKILL_LINK.findall(html):
        if owner.startswith("_") or owner in ("agents", "docs", "site") or (owner, repo) in repos:  # /site/ is not on GitHub
            continue
        repos.add((owner, repo))
        out.append(item(f"{owner}/{repo} ({skill})", f"https://github.com/{owner}/{repo}", "skills.sh", f"hot no. {len(out) + 1}"))
        if len(out) == SKILLS_SH_TOP:
            break
    return out


def parse_hn(text):
    out = []
    for h in json.loads(text)["hits"]:
        discussion = f"https://news.ycombinator.com/item?id={h['objectID']}"
        out.append(item(h["title"], h.get("url") or discussion, "Hacker News", f"{h['points']} HN points",
                        h["created_at"][:10], discussion=discussion))
    return out


def _date(text):
    if not text:
        return None
    text = text.strip()
    try:
        d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        d = parsedate_to_datetime(text)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def parse_feed(xml, source, since):
    root, out = ET.fromstring(xml), []
    for e in root.iter("item"):  # RSS
        d = _date(e.findtext("pubDate"))
        if d and d >= since:
            out.append(item(e.findtext("title") or "", e.findtext("link") or "", source, "new post", d.date().isoformat()))
    for e in root.iter(ATOM + "entry"):  # Atom, YouTube included
        d = _date(e.findtext(ATOM + "published") or e.findtext(ATOM + "updated"))
        link = next((l.get("href") for l in e.iter(ATOM + "link") if l.get("rel", "alternate") == "alternate"), "")
        if d and d >= since:
            out.append(item(e.findtext(ATOM + "title") or "", link, source, "new post", d.date().isoformat()))
    return out


def parse_changelog(md):
    out = []
    for section in re.split(r"^## ", md, flags=re.M)[1:CHANGELOG_VERSIONS + 1]:
        version, _, changes = section.partition("\n")
        out.append(item(f"Claude Code {version.strip()}", f"https://github.com/anthropics/claude-code/releases/tag/v{version.strip()}",
                        "Claude Code changelog", "new version", description=changes.strip()[:2000]))
    return out


def get_reddit(query, deadline):
    """One page of posts. Waits and retries when Arctic Shift is overloaded or down, until the deadline."""
    for wait in (*REDDIT_WAITS, None):
        if time.monotonic() > deadline:
            raise TimeoutError("time for Reddit is up")
        time.sleep(REDDIT_PAUSE)
        try:
            return json.loads(get(ARCTIC + urllib.parse.urlencode(query)))["data"]
        except OSError as e:  # HTTPError, URLError and timeouts
            if wait is None or (isinstance(e, urllib.error.HTTPError) and e.code not in (422, 429) and e.code < 500):
                raise
            time.sleep(wait)


def read_subreddit(name, since, deadline):
    query = {"subreddit": name, "after": int(since.timestamp()), "limit": 100, "sort": "desc",
             "fields": "id,title,score,num_comments,created_utc,url,selftext"}
    posts = []
    while True:
        page = get_reddit(query, deadline)
        posts += page
        if len(page) < query["limit"]:
            return rank_reddit(name, posts)
        query["before"] = page[-1]["created_utc"]


def rank_reddit(name, posts):
    """The top posts above the subreddit's average, each with its ratio to it: votes don't compare across subreddits."""
    average = sum(p["score"] for p in posts) / len(posts) if posts else 0
    out = []
    for p in sorted(posts, key=lambda p: -p["score"]):
        if len(out) == REDDIT_TOP or p["score"] <= average:
            break
        if p.get("selftext") in ("[removed]", "[deleted]"):
            continue
        discussion = f"https://www.reddit.com/r/{name}/comments/{p['id']}"
        host = urllib.parse.urlsplit(p.get("url") or "").netloc
        hosted = not host or host.endswith(("reddit.com", "redd.it"))  # text, image or video on Reddit itself
        out.append(item(p["title"], discussion if hosted else p["url"], f"r/{name}",
                        f"{p['score']} votes, {p['num_comments']} comments, {p['score'] / max(average, 1):.1f} times the r/{name} average",
                        datetime.fromtimestamp(p["created_utc"], timezone.utc).date().isoformat(),
                        discussion=discussion, description=(p.get("selftext") or "")[:600]))
    return out


AGGREGATORS = ("Hacker News", "hotskills.dev", "skills.sh", "Claude Code changelog")


def parse_sources(md):
    """{section: [lines]} from SOURCES.md: '## Feeds' with '- <name>: <url>', '## Subreddits' with '- <name>', '## Aggregators'."""
    out, section = {}, None
    for line in md.splitlines():
        if line.startswith("## "):
            section = out.setdefault(line[3:].strip().lower(), [])
        elif line.startswith("- ") and section is not None:
            section.append(line[2:].split(" (")[0].strip())  # "(...)" after an entry is a note for the reader
    return out


def sources(listed, now):
    since = now - WINDOW
    for name in listed.get("aggregators", []):
        read = {
            "Hacker News": lambda: parse_hn(get(HN.format(points=HN_MIN_POINTS, since=int(since.timestamp())))),
            "hotskills.dev": lambda: parse_hotskills(get(HOTSKILLS)),
            "skills.sh": lambda: parse_skills_sh(get(SKILLS_SH)),
            "Claude Code changelog": lambda: parse_changelog(get(CHANGELOG)),
        }.get(name)
        if not read:
            def read(name=name):
                raise ValueError(f"unknown aggregator, known: {', '.join(AGGREGATORS)}")
        yield name, read
    for line in listed.get("feeds", []):
        name, _, url = line.partition(": ")
        yield name, lambda url=url.strip(), name=name: parse_feed(get(url), name, since)
    deadline = time.monotonic() + REDDIT_BUDGET
    for name in listed.get("subreddits", []):
        name = name.removeprefix("r/")
        yield f"r/{name}", lambda name=name: read_subreddit(name, since, deadline)


def dedup(items, seen):
    out, kept = [], set(seen)
    for i in items:
        if i["url"] and i["url"] not in kept:
            kept.add(i["url"])
            out.append(i)
    return out


def main(argv=None):
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--seen", nargs="+", metavar="URL", help="append these URLs to state/seen.txt and exit")
    args = args.parse_args(argv)
    root = Path.cwd()
    seen_file = root / "state" / "seen.txt"
    if args.seen:
        seen_file.parent.mkdir(exist_ok=True)
        with seen_file.open("a", encoding="utf-8") as f:
            f.writelines(canonical(u) + "\n" for u in args.seen)
        return 0
    if not (root / "SOURCES.md").exists():
        sys.exit("SOURCES.md not found: run this from the discover workspace")
    listed = parse_sources((root / "SOURCES.md").read_text(encoding="utf-8"))
    seen = {canonical(l) for l in seen_file.read_text(encoding="utf-8").splitlines() if l.strip()} if seen_file.exists() else set()
    now = datetime.now(timezone.utc)
    found, errors = [], {}
    names = []
    for name, read in sources(listed, now):
        names.append(name)
        try:
            found += read()
        except Exception as e:  # one dead source must not stop the digest
            errors[name] = f"{type(e).__name__}: {e}"
    candidates = dedup(found, seen)
    (root / "candidates.json").write_text(
        json.dumps({"generated": now.isoformat(timespec="seconds"), "errors": errors, "candidates": candidates},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(f"{len(candidates)} candidates from {len(names) - len(errors)}/{len(names)} sources; errors: {errors or 'none'}")
    return 1 if names and len(errors) == len(names) else 0


if __name__ == "__main__":
    sys.exit(main())
