# discover

A digest of things to know or to try, picked for you from the sources you choose, every morning by email or in chat when you ask.
Each item says why it is there, what it would change for you, and the first step; "go deeper on 2" opens the original and gives you a verdict.

## Install

```bash
claude plugin marketplace add JuliusMaliwat/skills
claude plugin install juliusmaliwat-skills@juliusmaliwat
```

Then open Claude Code in an empty folder and type `/discover`.
It asks a few questions, writes `PROFILE.md`, `TOPICS.md` and `SOURCES.md` in that folder, and shows the first digest.

## Every morning by email

Say yes when it offers.
It needs the folder on GitHub, scheduled tasks on claude.ai/code, the plugin added to your claude.ai account and the Gmail connector.
Without them, ask for today's digest in chat.

## Your files

Your folder holds everything about you; the plugin holds only the method, so an update never touches your files.

## Development

Tests: `python -m unittest discover -s tests/discover` from the repo root.
