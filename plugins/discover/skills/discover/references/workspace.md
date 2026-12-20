# The workspace

One folder per user, ideally its own git repo: a scheduled task in the cloud sees only that repo.

| Path | What it holds | Written by |
|---|---|---|
| `AGENTS.md` | Optional: what this user wants differently from the skill's defaults | the user |
| `profile.md` | Who the user is for the digest: what they work on, learn, write, and what they already have | the skill, "Refresh the profile" |
| `topics.md` | What goes in the digest and how much, the language, what stays out | the skill, when the user asks |
| `sources.md` | Where the leads come from | the skill, when the user asks |
| `digests/YYYY-MM-DD.md` | The digest of a day, numbered items, the same text as the email | the run |
| `state/seen.txt` | Canonical URLs already proposed, one per line, never proposed again | the run |
| `state/picks.md` | The user's picks and their outlet, one dated line each | the skill |
| `state/preferences.md` | The user's explicit requests ("less about X"), one dated line each | the skill |
| `candidates.json` | What `fetch.py` found today; gitignored | `fetch.py` |

Each file has one writer, so a session and the scheduled run never conflict: the run never edits `profile.md`, `topics.md`, `sources.md`, `state/picks.md` or `state/preferences.md`.
State is plain text the user can read and correct by hand: no scores, no models.

## `topics.md`

```markdown
# Topics

Language: <the language of the digest>
Items: <how many per digest, 15 by default>

## Mix

- <n> about <topic>: <what it covers>
- ...

The places a topic cannot fill with good items go to the first one.
Every digest has one item outside the bubble: a topic or a source the user never picked.

## Out

<what never enters>
```

## `sources.md`

`fetch.py` reads `Aggregators`, `Feeds` and `Subreddits`; the run reads `Pages` and `Newsletters` itself.
Text in parentheses after an entry is a note for people.

```markdown
# Sources

## Aggregators

- Hacker News
- hotskills.dev
- skills.sh

## Feeds

- <name>: <RSS or Atom URL>

## Subreddits

- <name>

## Pages

- <URL of a page that changes, such as a GitHub commits page>

## Newsletters

- <sender address>
```

`Aggregators` knows four names: `Hacker News` (stories above 150 points), `hotskills.dev` (rising agent skills), `skills.sh` (the hot skills), `Claude Code changelog` (the last releases).
`Newsletters` needs the Gmail connector in the session or in the scheduled task; without it the run skips them and says so.

## `state/picks.md`

```markdown
# Picks

One line per pick, the newest last: `- YYYY-MM-DD: digest YYYY-MM-DD no. N, <title> (<url>) -> <outlet>`.
Outlet: `kept as a note`, `tried`, `writing idea`, `dropped`, `undecided`.
```

## `state/preferences.md`

```markdown
# Preferences

The user's explicit requests, one line each, the newest last: `- YYYY-MM-DD: <request>`.
They hold until the user removes them; a newer line wins over an older one.
```

## `.gitignore`

```
candidates.json
```
