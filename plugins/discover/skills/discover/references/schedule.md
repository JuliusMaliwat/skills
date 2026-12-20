# Schedule it

Every morning, by email, without opening a session.
What it needs: the workspace in a GitHub repo, a Claude plan with scheduled tasks in the cloud (claude.ai/code), and the Gmail connector on claude.ai to send the email.
Check each with the user, in this order, and stop at the first that is missing.

1. **GitHub.** The workspace is a git repo with a GitHub remote. Not yet: offer to create a private one (`gh repo create <name> --private --source . --push`).
2. **The plugin in the cloud.** The cloud session sees only the repo, so the repo declares the plugin. Write `.claude/settings.json` in the workspace, keeping what is there:

   ```json
   {
     "extraKnownMarketplaces": {
       "juliusmaliwat": { "source": { "source": "github", "repo": "JuliusMaliwat/skills" } }
     },
     "enabledPlugins": { "discover@juliusmaliwat": true }
   }
   ```

   Commit and push.
3. **The task.** Create it with Claude Code's `/schedule`, or at claude.ai/code: this repo only, the Gmail connector only, every morning at a time the user picks, with this prompt:

   > Use the discover skill for the scheduled run. Recipient: <address>. Time zone: <zone>. If today's digest is already in digests/ and its email was sent, stop.

   Ask the recipient address; never guess it.
4. **Test it.** Run the task once now, and check with the user that the email arrived and the digest is in the repo.

Something missing:

- **No Gmail connector**: the same task without a recipient. The digest lands in `digests/` every morning; the user reads it in chat ("today's digest").
- **No GitHub, or no plan with scheduled tasks**: no schedule. The user asks for today's digest in chat; the run takes about ten minutes.
