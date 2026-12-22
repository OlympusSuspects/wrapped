---
name: wrapped
description: Builds the user's year in Claude Code as an animated recap and opens it in the browser.
disable-model-invocation: true
allowed-tools: Bash(python3 *), Bash(python *), Bash(py *), PowerShell(python *), PowerShell(py *), Write
---

Build the user's Wrapped from start to finish without stopping for questions. Talk to the user in their language, briefly.

1. Run (it can take a minute):
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py" collect $ARGUMENTS`
   If `python3` is missing or does nothing (common on Windows), use `python`, then `py -3`, in both commands. Python 3.9 or newer is required.
   The output holds only numbers and short words. Do not read the prompts themselves: leave `history.jsonl`, the transcripts and `stats.json` closed.
   If it fails, tell the user what it said and stop.

2. Use Write to save this JSON, in English, to the `copy_file` path from the output:
   - `title`: a list of 2 lines, at most 12 characters each, UPPERCASE. A title that comes from the number that sets this person apart.
   - `roast`: one sentence for the card, at most 100 characters, third person without a gendered pronoun, friendly teasing, with one real number in it.
   - `captions`: `{"id": "one sentence"}` for the 4 to 6 funniest slides listed in `can_caption`, at most 110 characters, speaking to "you". Do not repeat the number the slide already shows. Keep the bad word count (`ar`) out of `title` and `roast`: the card is public.

   Use only numbers from `facts`. The card gets shared publicly: no comments on work performance, health or private life.

3. Run with the same options:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wrapped.py" render --copy "<copy_file>" $ARGUMENTS`

4. Tell the user their title, their two most surprising numbers and where the page is. The "Save card" button on the last slide downloads a PNG to share. The page itself shows their first message, so they should share the card and not the page.
