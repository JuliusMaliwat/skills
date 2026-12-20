# skills

Agent skills for Claude Code, one plugin per skill: install only the one you want.

## discover

A digest of things to know or to try, picked for you from the sources you choose, every morning by email or in chat when you ask.
Each item says why it is there, what it would change for you, and the first step; "go deeper on 2" opens the original and gives you a verdict.

```bash
claude plugin marketplace add JuliusMaliwat/skills
claude plugin install discover@juliusmaliwat
```

Then open Claude Code in an empty folder and type `/discover`.
It asks a few questions, writes your profile, your topics and your sources in that folder, and shows the first digest.
To get it every morning by email, say yes when it offers: it needs the folder on GitHub, scheduled tasks on claude.ai/code and the Gmail connector.

Your folder holds everything about you; the plugin holds only the method, so an update never touches your files.

## Development

Tests: `python -m unittest discover -s tests` from `plugins/<name>/`.
Validation: `claude plugin validate --strict .` from the root.

## License

MIT
