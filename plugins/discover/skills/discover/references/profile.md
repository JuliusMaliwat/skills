# Refresh the profile

`profile.md` is all a scheduled run knows about the user, so a stale profile proposes things they already have.

1. Gather what the session knows about the user: its instructions and what they point to (notes, summaries of what the user works on), the skills and plugins installed (`~/.claude/plugins/installed_plugins.json`, the `.claude/skills/` folders the session sees), and `state/picks.md`.
2. Ask only about what is missing or looks out of date.
3. Rewrite `profile.md` under its existing headings and in its language, with today's date. Facts only: what they work on now, what they learn, what they write and its themes, and everything they already have, each skill or plugin with its repo URL.
   Leave out whatever `topics.md` keeps out.
4. Save only if something besides the date changed.

Done when every skill, plugin and source from step 1 is in the file.
