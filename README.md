# Wrapped for Claude Code

Your year in Claude Code, as an animated recap with a card to share. How many letters you typed, what you call Claude, your longest streak, how fast you burned through a limit, and a title Claude writes just for you.

![Slides from a made-up user](docs/slides.png)

## Install

In Claude Code:

    /plugin marketplace add OlympusSuspects/wrapped
    /plugin install wrapped@olympussuspects

Start a new session and type:

    /wrapped

A minute or so later your recap opens in the browser. The last slide has a **Save card** button.

Press start and it plays with music. `M` mutes, space pauses, the arrow keys move between slides.

You need Python 3.9 or newer. Every change is tested on Windows and Linux; macOS is what it is developed on. If something breaks, please open an issue.

## Privacy

- The script never connects to the internet. Everything it makes stays in `~/claude-wrapped/<year>/`.
- Your own Claude writes the title and jokes. It is given numbers, the words you use most and your most used commands, not your prompts.
- The page shows your first message. Share the card, not the page.

## What gets counted

| Numbers | Source | Goes back |
|---|---|---|
| Letters, words, hours, streaks | Terminal prompt history, plus transcripts for the desktop app and editors | Terminal: as long as you have used it. Other apps: as far as transcripts go |
| Session time, tokens, limits, tools | Transcripts | 30 days, unless you changed it |

Claude Code deletes transcripts after 30 days by default. Raise `cleanupPeriodDays` in `~/.claude/settings.json` to have more to look back on next year.

**A number looks too low?** The end of the output says how many prompts were found, from which app and since when. Chats on claude.ai, sessions on other computers and transcripts that were already deleted cannot be counted.

Pasted text is left out where Claude Code marks it as pasted. Session times are estimates: more than 10 quiet minutes counts as a break, and time Claude spends working is included.

## Options

Add these after the command:

- `--year 2026`: another year. In January the default is last year.
- `--dir <folder>`: a Claude config folder that was not found. `~/.claude*`, `~/.config/claude*` and any `CLAUDE_CONFIG_DIR` in your shell settings are found on their own, and accounts are added together.

Without Claude, using built-in jokes: `python3 plugins/wrapped/scripts/wrapped.py`

## Tests

    python3 -m unittest discover tests

MIT licensed. A fan project, not affiliated with or endorsed by Anthropic.
