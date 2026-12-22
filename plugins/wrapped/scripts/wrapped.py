#!/usr/bin/env python3
"""Your year in Claude Code.  collect: measure and print a short brief.  render: build and open the page."""
import argparse, datetime as dt, html, json, os, re, sys, webbrowser
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import TICS, analyze, low

MONTHS = "January February March April May June July August September October November December".split()
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
BG = dict(ar="tan", s0="blue", f="night", s1="sun", km="green", qz="night", s2="tan", pd="green", k="pink", d="blue", tc="night", dv="tan", im="sun", s3="night", ni="blue", s4="pink",
          mo="tan", s5="green", s6="blue", ss="pink", tl="night", tk="sun", lm="tan", ca="pink", s7="sun", cm="night", lg="green", o="blue", s8="tan")
SECS = dict(ar=9, s0=5, f=9, qz=14, s2=7, k=8, d=7, dv=7, im=7, s5=9, tl=9, tk=8, lm=9, ss=9, o=6, s8=0)
FIXED = {"s0", "f", "qz", "s2", "k", "s8"}  # these keep their place in the story
NO_CAPTION = {"s0", "f", "qz", "s4", "ca", "s8"}
e = html.escape
def num(n): return f"{round(n):,}"
def dec(n): return f"{n:.1f}".replace(".0", "")
def plural(n, word): return f"{num(n)} {word}{'' if n == 1 else 's'}"
def hour(h): return f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}"
def clock(t): return f"{t.hour % 12 or 12}:{t:%M} {'AM' if t.hour < 12 else 'PM'}"
def day(d, wd=False): d = dt.date.fromisoformat(d[:10]); return (DAYS[d.weekday()] + ", " if wd else "") + f"{MONTHS[d.month-1]} {d.day}"
def p(t, d, cap=False): return f'<p class="r{" cap" if cap else ""}" style="--d:{d}s">{t}</p>'
def mid(t, d): return f'<div class="mid r" style="--d:{d}s">{t}</div>'
def big(v, x="", cls=""): return f'<div class="big{cls}" data-n="{v}" data-x="{x}">0</div>'
def censor(w): return w[0] + "█" * max(1, len(w) - 2) + w[-1]
def bars(rows):
    top = max(v for _, v in rows) or 1
    return '<div class="hb">' + "".join(f'<div style="--i:{i};--w:{v/top*100:.2f}%"><span>{e(k)}</span><i><b></b></i><em>{num(v)}</em></div>' for i, (k, v) in enumerate(rows)) + "</div>"


def slides(s, caps):
    """[(id, html, fact)] for everything this person has enough data for."""
    out, L, C, G = [], s["lang"], s["cal"], s["log"]; sig = L["signature"]; w = e(sig["word"]) if sig else ""
    def add(i, body, caption, delay, fact, tail=""): out.append((i, body + p(e(caps.get(i) or caption), delay, True) + tail, fact))
    since = f"in the last {max(30, G['days'] if G['days'] > 31 else 30)} days" if G else ""; Since = since[:1].upper() + since[1:]
    out.append(("s0", '<h1 class="big" id="ttl"></h1>' + p("You told Claude a lot this year" + (f", from {s['accounts']} accounts" if s["accounts"] > 1 else "") + ". We counted.", 1.3), None))
    if s["first"]:
        t = dt.datetime.fromisoformat(s["first"]["at"]); starts = sig and low(s["first"]["text"]).startswith(low(sig["word"]))
        out.append(("f", p(f"{day(s['first']['at'])}, {clock(t)}. " + ("Your first message on record:" if s["first"]["real"] else "One of your first messages this year:"), .1) + f'<div id="ty" aria-label="{e(s["first"]["text"])}"></div>' + mid("The very first word gave you away." if starts else "And so it began.", 4.2), None))
    n = s["letters"] / 400000; pages = max(1, round(s["letters"] / 1800))
    add("s1", '<canvas class="bg" aria-hidden="true"></canvas>' + p("Letters you typed to Claude", .2) + big(s["letters"]) + mid((f"That's {dec(n) if n < 10 else num(n)} novel{'' if dec(n) == '1' else 's'}." if n >= 1 else f"That's {plural(pages, 'page')}."), 2.2),
        "At 400,000 letters a novel. None of them has an ending." if n >= 1 else "At 1,800 letters a page. The novel is coming along.", 2.7, f"{num(s['letters'])} letters in {plural(s['prompts'], 'prompt')}")
    km = s["chars"] * 2 / 1e5
    if km >= .5:
        c = f"A marathon, plus {num(km-42.2)} km more." if 42.7 <= km < 84 else f"{dec(km/42.2)} marathons." if km >= 84 else "More than a half marathon." if km >= 21.1 else f"About {plural(max(1, round(km/.4)), 'lap')} of a running track."
        add("km", p("On the keyboard, your fingers traveled about", .1) + big(round(km) if km >= 2 else round(km * 1000), " km" if km >= 2 else " m") + '<svg id="road" viewBox="0 0 1000 170" aria-hidden="true"><path pathLength="1" d="M20 130C180 10 260 160 420 90S640 10 740 90 900 140 980 40"/><circle r="17"><animateMotion dur="3s" begin="indefinite" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".3 0 .2 1" path="M20 130C180 10 260 160 420 90S640 10 740 90 900 140 980 40"/></circle></svg>' + mid("without leaving the desk.", 1), "At 2 cm per key, spaces included. " + c, 1.6, f"fingers traveled about {dec(km)} km (estimate)")
    if sig and sig["count"] >= 50:
        c = sig["count"]; opts = [(round(c * .1), 0), (round(c * .42), 0), (c, 1)] if c % 2 == 0 else [(round(c * .42), 0), (c, 1), (round(c * 2.3), 0)]
        out.append(("qz", p("Take a guess", .1) + mid(f'How many times did you say "{w}" to Claude this year?', .3) + '<div id="opt" class="r" style="--d:.8s">' + "".join(f'<button data-v="{v}"{" data-ok" if ok else ""}>{num(v)}</button>' for v, ok in opts) + '</div><p id="qa" aria-live="polite">&nbsp;</p>', None))
    if sig:
        rate = sig["count"] / C["active"]
        add("s2", f'<div class="rows" data-t="{e(" ".join(sig["forms"]))}"></div>' + big(sig["count"], cls=" slam") + mid(f'times you said "{w}".', .9), f"About {num(rate)} for every day you showed up." if rate >= 1.5 else "Consider it your signature.", 1.5, f'signature word "{sig["word"]}": {num(sig["count"])} times')
    ad = L["address"]
    if len(ad) >= 2 and sum(c for _, c in ad) >= 20:
        own = [k for k, _ in ad].index("claude") if "claude" in dict(ad) else -1
        add("pd", mid("What you called Claude", .1) + bars(ad), {0: "By name. Very professional.", 1: "Its real name came second."}.get(own, "It rarely heard its own name." if own > 0 else "You never once used its name."), 1.8, "called Claude: " + ", ".join(f"{k} {num(c)}" for k, c in ad))
    if G and sig and sig["kind"] == "address" and G["echo"] >= 10:
        add("k", '<div id="pp">' + "".join(f'<span class="{c}">{e(x)}</span>' for c, x in (("me", sig["forms"][0]), ("cl", sig["word"]), ("me", sig["forms"][-1]), ("cl", sig["word"] + "!"))) + "</div>" + p("And Claude called you", 1.7) + big(G["echo"]) + mid(f'times "{w}" right back.', 1.9), f"All {since}. It's contagious.", 2.4, f'Claude said "{sig["word"]}" back {num(G["echo"])} times {since}')
    if L["tics"]:
        t, c = L["tics"][0]; add("d", f'<div id="tun" data-t="{e(t)}" aria-hidden="true"></div>' + big(c) + mid(f'times you said "{e(t).replace(" ", "&nbsp;")}".', .5), TICS[t][2], 1.1, f'"{t}" {num(c)} times')
    if len(L["tics"]) >= 3: add("tc", mid("Words you can't quit", .1) + bars(sorted(L["tics"], key=lambda x: -x[1])), "Claude knows these by heart.", 1.9, "favorite words: " + ", ".join(f"{k} {num(c)}" for k, c in L["tics"]))
    A = s.get("slang") or dict(count=0)
    if A["count"] >= 3:
        every = s["prompts"] / A["count"]
        rate = f"About once every {num(every)} prompts. " if every >= 1.5 else "Pretty much every prompt. "
        add("ar", p("When you lost your cool", .1) + big(A["count"]) + mid("times you used bad words.", .5) + bars([(censor(k), n) for k, n in A["top"]]), rate + ("Claude heard all of it and took none of it personally." if every < 100 else "A saint, by developer standards."), 2.2, f"bad words (use on this slide only, never in title or roast): {num(A['count'])} times, about once every {num(every)} prompts")
    if L["goon"][1] >= 10: add("dv", f'<div id="key" aria-hidden="true"><span>{L["goon"][0]}</span><kbd>⏎</kbd></div>' + big(L["goon"][1]) + mid(f'prompts that just said "{L["goon"][0]}".', .5), "The shortest brief. The deepest trust.", 1.1, f'the whole prompt was just "{L["goon"][0]}" {num(L["goon"][1])} times')
    if s["images"] >= 10: add("im", '<div id="ph" aria-hidden="true"></div><div class="box">' + big(s["images"]) + mid("images you showed it.", .6), "Explaining would have taken longer.", 1.2, f"{num(s['images'])} images", "</div>")
    H = C["hours"]; pk = H.index(max(H)); night = sum(H[:6])
    add("s3", f'<svg id="clock" viewBox="-250 -250 500 500" role="img" aria-label="Prompts by hour, peak at {hour(pk)}"></svg>', f"Your peak hour is {hour(pk)}." + (f" But the hour after midnight still got {plural(H[0], 'prompt')}." if H[0] >= 30 else " After midnight, things go quiet."), 1.6, f"peak hour {hour(pk)}, {round(100*night/s['prompts'])}% of prompts between midnight and 6 AM")
    if night >= max(30, .05 * s["prompts"]): add("ni", '<div id="moon" aria-hidden="true"></div>' + p("Between midnight and 6 AM", .1) + big(night) + mid("prompts.", .5), "Claude doesn't sleep. That was not a challenge.", 1.1, f"{num(night)} prompts between midnight and 6 AM")
    top = [(dt.date.fromisoformat(d), c) for d, c in C["top"]]
    if len(top) == 3 and top[2][1] >= 10:
        we = all(d.weekday() > 4 for d, _ in top); same = len({d.month for d, _ in top}) == 1
        out.append(("s4", mid("Your three busiest days", .1) + '<div class="cal">' + "".join(f'<div style="--d:{.5+i*.3:.1f}s"><b>{MONTHS[d.month-1].upper()}</b><strong>{d.day}</strong><span>{DAYS[d.weekday()]}, {plural(c, "prompt")}</span></div>' for i, (d, c) in enumerate(top)) + "</div>" + mid("All of them weekends." if we else f"All of them in {MONTHS[top[0][0].month-1]}." if same else "What happened there?", 2), "busiest days: " + "; ".join(f"{day(d.isoformat(), True)} ({c})" for d, c in top)))
    M = C["months"]
    if len(M) >= 3:
        hi, lo = max(M, key=lambda x: x[1]), min([x for i, x in enumerate(M) if (i or C["first"][8:] <= "07") and (i < len(M) - 1 or C["last"][8:] >= "25")] or M, key=lambda x: x[1])  # half months cannot be the quietest
        add("mo", mid(f"What happened in {MONTHS[hi[0]-1]}?", .1) + '<div id="mb">' + "".join(f'<div style="--i:{i};--h:{v/hi[1]*100:.1f}%"{" class=x" if m == hi[0] else ""} title="{MONTHS[m-1]}: {num(v)}"><em>{num(v)}</em><b></b><span>{MONTHS[m-1][:3]}</span></div>' for i, (m, v) in enumerate(M)) + "</div>", f"{plural(hi[1], 'prompt')} in one month. The quietest was {MONTHS[lo[0]-1]}, with {num(lo[1])}.", 1.6, f"busiest month {MONTHS[hi[0]-1]} ({num(hi[1])})")
    if C["streak"] >= 3:
        g = C["gap"] >= 5
        add("s5", big(C["streak"]) + mid("days without a break.", .3) + '<div id="grid"></div><div class="lg"><span><i style="background:#58b48f"></i>Active day</span><span><i style="background:var(--sun)"></i>Longest streak</span>' + ('<span><i style="background:var(--tan)"></i>The breakup</span>' if g else "") + "</div>", f"Then, in {MONTHS[C['gap_month']-1]}, {C['gap']} days of silence. Claude would rather not talk about it." if g else f"You talked to Claude on {num(C['active'])} days in total.", 2.4, f"{C['streak']}-day streak, longest break {C['gap']} days")
    if G:
        if G["hours"] >= 2: add("s6", p(Since, .1) + big(round(G["hours"]), " hours") + '<div id="term" aria-hidden="true"></div>', f"At one point you had {G['peak']} sessions going at once." if G["peak"] > 1 else "One window at a time. Admirable.", 2, f"{num(G['hours'])} hours {since}, up to {G['peak']} sessions at once")
        if G["longest_h"] >= 1.5:
            r = G["run_min"]; run = (f"{r//60} h " if r >= 60 else "") + f"{r%60} min"
            add("ss", p("Your longest session", .1) + big(round(G["longest_h"]), " hours") + '<div id="cl" aria-hidden="true"><div></div></div>' + mid("in a single chat.", .6), (f"Spread over {dec(G['longest_span_d'])} days, breaks not counted. " if G["longest_span_d"] >= 1.5 else "Breaks not counted. ") + f"Longest stretch without a pause: {run}.", 1.3, f"longest session {dec(G['longest_h'])} hours")
        if G["tools"] >= 50 and len(G["groups"]) >= 2: add("tl", p(f"{Since}, Claude did", .1) + big(G["tools"]) + mid("things for you.", .4) + bars(G["groups"]), "These were its favorites. It never complained.", 2, f"{num(G['tools'])} tool uses, mostly {G['groups'][0][0]}")
        if G["token_day"] and G["token_day"][1] >= 1e6: add("tk", '<div class="rows" data-t="tok en s"></div>' + p("Your token record: " + day(G["token_day"][0], True), .1) + big(G["token_day"][1]) + mid("tokens in one day.", .6), "Mostly Claude rereading the same chat. It never got tired of you.", 1.3, f"{num(G['token_day'][1])} tokens in one day")
        if G["limit"]:
            l = G["limit"]; a, b = (dt.datetime.fromisoformat(l[k]) for k in ("begin", "end")); m = l["minutes"]
            add("lm", p("Fastest you burned through a 5-hour limit", .1) + big(m, " min") + f'<div id="ba" style="--w:{m/3:.2f}%" role="img" aria-label="A 300 minute limit used up in {m} minutes"><i></i><span>0</span><span>5 hours</span></div>' + mid("The limit never stood a chance.", 2), f"{day(l['begin'])}, {clock(a)} to {clock(b)}. You hit the limit {'once' if l['hits'] == 1 else str(l['hits']) + ' times'} {since}.", 2.5, f"5-hour limit gone in {m} minutes, limit hit {l['hits']} times")
        if G["works"] >= 20 and L["broken"] >= 5: out.append(("ca", '<div id="du"><div>' + p(f"Claude, {since}", .1) + big(G["works"]) + mid('times "it works".', .5) + "</div><div>" + p("You, all year", .8) + big(L["broken"]) + mid('times "it doesn\'t work".', 1.2) + "</div></div>", f"Claude said it works {num(G['works'])} times, the user said it doesn't {num(L['broken'])} times"))
        if G["right"] >= 5: add("s7", '<div id="bub" aria-hidden="true"></div><div class="box">' + p("Claude told you", .1) + big(G["right"]) + mid('times you were right.', .9), f"{Since}. " + (f"You cut it off mid-sentence {G['interrupt']} times." if G["interrupt"] >= 3 else "And you let it finish every time. Almost."), 1.5, f"Claude said you're right {num(G['right'])} times, got interrupted {G['interrupt']} times", "</div>")
    cm = s["commands"]
    if len(cm) >= 3 and sum(c for _, c in cm) >= 20: add("cm", mid("Your favorite commands", .1) + bars(cm), "Your fingers type these on their own.", 1.9, "commands: " + ", ".join(f"{k} {c}" for k, c in cm))
    if s["login"] >= 30:
        k = min(5, max(1, s["accounts"])); add("lg", '<div id="ac" aria-hidden="true">' + "".join(f'<div style="--i:{i}"><b>account {i+1}</b><span>/login</span></div>' for i in range(k)) + "</div>" + big(s["login"]) + mid("times you typed /login.", .5), f"Hopping between {s['accounts']} accounts." if k > 1 else "Nice to meet you, again.", 1.1, f"{s['login']} logins")
    if s["shout"]:
        one = s["shouts"] == 1
        out.append(("o", p(f"In {plural(s['prompts'], 'prompt')}, you shouted {'exactly once' if one else num(s['shouts']) + ' times'}:", .1) + f'<div id="on" class="big" style="--n:{max(6, len(s["shout"]))}">{e(s["shout"])}</div>' + p(e(caps.get("o") or ("The only long message you wrote in all caps." if one else "And that was the short one.")), 1.6), f"shouted in all caps {'once' if one else num(s['shouts']) + ' times'}"))
    out.append(("s8", '<div id="cw"><canvas id="card" width="1080" height="1350" role="img" aria-label="Share card"></canvas></div><div class="r" style="--d:1.4s"><button id="dl">Save card</button> <button id="re">Watch again</button></div><p class="src">' + e(counted(s)) + "</p>", None))
    for i in range(1, len(out) - 1):  # two neighbours in the same colour lose the transition: pull a different one forward
        if BG[out[i][0]] != BG[out[i-1][0]] or out[i][0] in FIXED: continue
        for j in range(i + 1, min(i + 5, len(out) - 1)):
            if out[j][0] not in FIXED and BG[out[j][0]] != BG[out[i-1][0]]: out.insert(i, out.pop(j)); break
    return out


def default_copy(s):
    """Used when Claude did not write a title."""
    L, C, sig = s["lang"], s["cal"], s["lang"]["signature"]; n = s["prompts"]; night = sum(C["hours"][:6]); we = sum(d[0] for i, d in enumerate(C["days"]) if (i + C["pad"]) % 7 > 4) / n
    if sig and sig["kind"] == "address" and sig["count"] >= 50: return dict(title=["CHIEF", sig["word"].upper()], roast=f"Called Claude \"{sig['word']}\" {num(sig['count'])} times. They're family now.")
    if night / n >= .15: return dict(title=["NIGHT", "OWL"], roast=f"Sent {num(night)} prompts after midnight. Claude doesn't sleep either.")
    if sig and sig["kind"] == "polite": return dict(title=["ROYAL", "MANNERS"], roast=f"Said \"{sig['word']}\" {num(sig['count'])} times. The robots will remember.")
    if s["median"] <= 25: return dict(title=["FEW", "WORDS"], roast=f"Half of their prompts are under {s['median'] + 1} letters. Claude guesses the rest.")
    if we >= .33: return dict(title=["WEEKEND", "WARRIOR"], roast=f"{round(we*100)}% of their prompts came on a weekend.")
    return dict(title=["PROMPT", "MACHINE"], roast=f"{plural(n, 'prompt')} and still not done.")


def clean_copy(raw, s):
    base = default_copy(s); raw = raw if isinstance(raw, dict) else {}; t = raw.get("title")
    t = [str(x).strip().upper() for x in ([t] if isinstance(t, str) else t if isinstance(t, list) else []) if str(x).strip()][:2]
    if t and all(len(x) <= 14 for x in t): base["title"] = t
    if isinstance(raw.get("roast"), str) and 0 < len(raw["roast"]) <= 120 and not re.search(r"\bsw[eo]a?r|\bcurs|bad word|profan", raw["roast"], re.I):  # the card is public
        base["roast"] = raw["roast"].strip()
    c = raw.get("captions"); base["captions"] = {k: v.strip() for k, v in c.items() if k in BG and isinstance(v, str) and 0 < len(v) <= 130} if isinstance(c, dict) else {}
    return base


def card_tiles(s):
    c = s["letters"]; sig = s["lang"]["signature"]; H = s["cal"]["hours"]; k = s["cal"]["streak"]
    return [[dec(c / 1e6) + "M" if c >= 1e6 else num(c / 1000) + "K" if c >= 1000 else str(c), "letters typed"], [num(sig["count"]), f'times saying "{sig["word"]}"'] if sig else [num(s["prompts"]), "prompts sent"],
            [plural(k, "day"), "longest streak"], [hour(H.index(max(H))), "peak hour"]]


def render(s, copy, out):
    copy = clean_copy(copy, s); sl = slides(s, copy["captions"]); C = s["cal"]; sig = s["lang"]["signature"]; first = s["first"]["text"] if s["first"] else ""
    data = dict(year=s["year"], hours=C["hours"], days=C["days"], pad=C["pad"], first=first, hl=len(sig["word"]) if sig and low(first).startswith(low(sig["word"])) else 0, peak=s["log"]["peak"] if s["log"] else 1,
                line=(sig["word"] if sig and sig["kind"] == "address" else "ok"), times=[SECS.get(i, 8) for i, _, _ in sl], title=copy["title"], roast=copy["roast"], tiles=card_tiles(s), range=f"{day(C['first'])} to {day(C['last'])}, {s['year']}")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html"), encoding="utf-8") as f: page = f.read()
    parts = {"__YEAR__": str(s["year"]), "__SLIDES__": "\n".join(f'<section class="s" id="{i}">{h}</section>' for i, h, _ in sl), "__DATA__": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "").replace("\u2029", "")}
    path = os.path.join(out, "wrapped.html")
    with open(path, "w", encoding="utf-8") as f: f.write(re.sub("__YEAR__|__SLIDES__|__DATA__", lambda m: parts[m.group(0)], page))
    os.chmod(path, 0o600); return path, len(sl), sum(data["times"])


def counted(s):
    names = {"terminal": "the terminal", "claude-desktop": "the desktop app", "claude-vscode": "VS Code", "cli": "terminal transcripts"}
    return "Counted " + ", ".join(f"{plural(n, 'prompt')} from {names.get(k, k)}" for k, n in s["sources"].items() if n) + f", {day(s['cal']['first'])} to {day(s['cal']['last'])}."


def main():
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    now = dt.date.today(); a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("step", choices=["collect", "render", "all"], nargs="?", default="all"); a.add_argument("--year", type=int, default=now.year - (now.month == 1), help="default: this year, or last year in January")
    a.add_argument("--dir", action="append", default=[], help="extra Claude config folder"); a.add_argument("--out", help="default: ~/claude-wrapped/<year>"); a.add_argument("--copy", help="JSON file with title, roast, captions"); a.add_argument("--no-open", action="store_true")
    o = a.parse_args(); out = os.path.abspath(os.path.expanduser(o.out or f"~/claude-wrapped/{o.year}")); os.makedirs(out, mode=0o700, exist_ok=True); sf = os.path.join(out, "stats.json")
    if o.step in ("collect", "all"):
        s = analyze(o.year, o.dir)
        if not s: sys.exit(f"No Claude Code history found for {o.year}. If it lives in another folder, add: --dir <folder>")
        with open(sf, "w", encoding="utf-8") as f: json.dump(s, f, ensure_ascii=False)
        os.chmod(sf, 0o600)
        if o.step == "collect":
            sl = slides(s, {}); print(json.dumps(dict(year=o.year, counted=counted(s), copy_file=os.path.join(out, "copy.json"), fallback=default_copy(s), facts={i: f for i, _, f in sl if f}, can_caption=[i for i, _, _ in sl if i not in NO_CAPTION]), ensure_ascii=False, indent=1)); return
    try:
        with open(sf, encoding="utf-8") as f: s = json.load(f)
    except OSError: sys.exit("Run collect first.")
    copy = {}
    if o.copy:
        try:
            with open(os.path.expanduser(o.copy), encoding="utf-8") as f: copy = json.load(f)
        except (OSError, ValueError) as x: print(f"Could not read the copy file, using the built-in text: {x}", file=sys.stderr)
    path, n, sec = render(s, copy, out); print(f"{path}\n{n} slides, about {sec//60} min {sec%60} s\n{counted(s)}")
    if not o.no_open: webbrowser.open(Path(path).as_uri())

if __name__ == "__main__": main()
