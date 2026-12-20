---
name: discover
description: 'A daily digest of things to know or to try, picked for you from the sources you choose, and what to do with each: go deeper on an item, get more or less of a topic, reread a past digest, refresh your profile, schedule it by email. Use for /discover, when the user asks for today''s digest, points at a digest item ("go deeper on 2", "approfondisci la 2 di oggi", "the third one from yesterday"), asks for more or less of a topic, or wants the digest scheduled.'
---

# discover

A digest item is a lead. This skill finds the leads and turns one lead into one decision.

The skill holds the method; everything about the user lives in their workspace, a folder of their own, ideally its own git repo.
Its files are in [references/workspace.md](references/workspace.md).
The plugin's scripts are `${CLAUDE_SKILL_DIR}/scripts/fetch.py` and `${CLAUDE_SKILL_DIR}/scripts/render.py`, Python standard library only; run them from the workspace.

## First, the workspace

1. Find it: the folder with `TOPICS.md`, either the current one or the one the session's instructions point to for discover.
   None, and the current folder is empty: it becomes the workspace. None, and the current folder holds something else: propose a new folder of its own (the daily commits would clutter a project) and ask where.
2. Read its `AGENTS.md` first, if it has one: what it says about this user wins over the defaults here.
3. No `TOPICS.md` yet: run [references/setup.md](references/setup.md) before anything else.
4. A git workspace: `git pull` before reading, commit and push after writing.

## Today's digest

Asked in chat ("today's digest", `/discover` with nothing else): if `digests/<today>.md` exists, show it as it is.
Else follow [RUN.md](RUN.md) with the chat as the outlet: skip the email, show the digest in chat, and save as RUN.md says.

## Go deeper on an item

"Go deeper on 2", "the third one from yesterday".

1. Find the item in `digests/<date>.md`, today's unless the user names another day. No file: say so and stop.
2. Open the original: read the whole post, the README and the code of a repo, the transcript of a video. Reddit often blocks: read the post through Arctic Shift as [RUN.md](RUN.md) says, and its comments at `https://arctic-shift.photon-reddit.com/api/comments/search?link_id=<id>&limit=50`.
3. Read what the user already has on it: `PROFILE.md`, and whatever the session already knows about them.
4. Answer in the shape below and wait for the user's ok.
5. Do the approved outlet.
6. Log the pick in `state/picks.md`, in the format at its top. Undecided is an outcome too: log it, and rewrite the line when the user decides.

Done when the log line is saved.

### Lead with the verdict

The first line says what to do with the lead, and why.

Bad: "This is an interesting repo with several components..."
Good: "Drop it: your test setup already does this, and the only new part is a config file."

### Say what changes

Name the thing of the user's that would be different tomorrow. Nothing would be: that is a drop.

Bad: "It could improve your workflow."
Good: "Your weekly review would stop asking you to sort notes: this hook sorts them at commit. About 1 hour to try."

### Recommend one outlet

| The lead is | Outlet |
|---|---|
| worth keeping as knowledge | a note where the user keeps what they know |
| something to try or to build | the first concrete step, in the repo it changes |
| material for something the user writes | an idea, where they keep their drafts |
| none of these | drop |

Bad: "We could save it, try it, or write about it. What do you prefer?"
Good: "Try it on your blog repo: install, run it once, 15 minutes. Ok?"

## More or less of a topic

Add the request to `state/preferences.md`, in the user's words and in the format at its top. Remove the older line it reverses.

Bad: "- less Obsidian" when the user said "enough Obsidian plugins, themes are fine".
Good: their sentence, whole.

Confirm in one line: what changes, from the next digest.
A new source, or one to drop, goes in `SOURCES.md` instead.

## Reread a digest

Show `digests/<date>.md` as it is.

## Refresh the profile

Follow [references/profile.md](references/profile.md).

## Schedule it

Follow [references/schedule.md](references/schedule.md).

## The scheduled run

A scheduled task that asks for "the scheduled run" follows [RUN.md](RUN.md), with the recipient its prompt gives.

## Before sending

Read only your first and last line. They must give the verdict and the one thing to answer. Everything in between earns its place by changing that answer.
