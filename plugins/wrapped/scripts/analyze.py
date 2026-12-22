"""Reads local Claude Code history and turns it into one stats dict. Never uses the network."""
import collections, datetime as dt, glob, json, math, os, re, unicodedata
from multiprocessing import Pool

FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")
def low(s): return s.replace("I", "ı").replace("İ", "i").lower()
def fold(s): return low(s).translate(FOLD)

ADDRESS = {  # what people call Claude (matched on folded words, any language)
    "bro": r"bro+m?|bruh", "dude": r"dude", "buddy": r"buddy", "mate": r"mate", "homie": r"homie", "boss": r"boss", "chief": r"chief", "bestie": r"bestie", "sir": r"sir", "pal": r"pal", "amigo": r"amigo",
    "claude": r"(claude|clade|klod)\w*", "kanka": r"(kank|knk|knaka|kaknam|knakam|kanq|qank|qnq)\w*", "abi": r"a+bi(m|cim|cigim)?", "hocam": r"hocam?", "reis": r"reis(im)?", "usta": r"ustam?", "moruk": r"moruk"}
POLITE = {"please": r"please|pls|plz", "lütfen": r"lutfen", "bitte": r"bitte"}
TICS = {  # phrase: (regex on folded text, ordinary rate per 1000 words (rough guess), caption)
    "actually": (r"\bactually\b", 1, "The first version was never the real version."), "also": (r"\balso\b", 4, "No request ever ended on the first try."),
    "just": (r"\bjust\b", 5, "It was never just that."), "wait": (r"\bwait\b", .5, "Claude waited."), "maybe": (r"\bmaybe\b", 1, "Certainty is overrated."),
    "hmm": (r"\bhm+\b", .2, "Thinking counts as work."), "basically": (r"\bbasically\b", .4, "Basically."), "again": (r"\bagain\b", 1, "Claude remembers. Probably."),
    "ok": (r"\bok(?:ay)?\b", 2, "And then you asked for one more thing."), "quickly": (r"\bquick(?:ly)?\b", .5, "It was not quick."), "perfect": (r"\bperfect\b", .4, "Followed by a small change."),
    "bir de": (r"\bbir de\b", 1.5, "No request ever ended on the first try."), "yani": (r"\byani\b", 4.5, "Point taken."), "aslında": (r"\baslinda\b", 1.5, "The first version was never the real version."),
    "tamam": (r"\btamam\b", 2.5, "And then you asked for one more thing."), "falan": (r"\bfalan\b", 1.5, "Details were optional."), "hadi": (r"\bhadi\b", .4, "Claude was going as fast as it could."), "neyse": (r"\bneyse\b", .4, "Moving on.")}
SLANG = {  # swearing and name calling. Turkish letters are kept, folding would make innocent words match
    "siktir": r"(?:has+|hay )?siktir\w*|sikti[gğ]\w*|sikey[iı]m|sikiyim|siker(?:im|ler|iz)\w*|sikik\w*|sikim(?:de|e|in)?|sktr\w*", "amk": r"amk|amına\w*|amina ko\w+",
    "göt": r"göt(?!ür)\w*|gotu(?:n|ne|nu|nden)", "piç": r"piç\w*", "orospu": r"orospu\w*|oç", "yarrak": r"yarra[kgğ]\w*", "taşşak": r"taşşa[kğ]\w*|tassa[kg]\w*", "bok": r"boktan|bok gibi",
    "şerefsiz": r"[şs]erefsiz\w*", "yavşak": r"yavşa[kğ]\w*", "pezevenk": r"pezeven[kg]\w*", "gavat": r"gavat\w*", "gerizekalı": r"geri ?zek[aâ]l[ıi]\w*|gerzek\w*", "salak": r"sala[kğ](?:s[ıi]n|ça|l[ıi]k|lar)?", "aptal": r"aptal\w*",
    "mal": r"mal(?= m[ıi]s[ıi]n)|mals[ıi]n|mal herif", "ahmak": r"ahma[kğ]\w*", "dangalak": r"dangala[kğ]\w*", "beyinsiz": r"beyinsiz\w*", "embesil": r"embesil\w*", "manyak": r"manya[kğ](?:s[ıi]n|l[ıi]k|ça)?", "ulan": r"ulan",
    "lanet": r"lanet(?: olsun)?", "kahretsin": r"kahretsin", "defol": r"defol(?:un|up|sun)?", "fuck": r"(?:mother)?fuck\w*", "shit": r"(?:bull)?shit\w*", "wtf": r"wtf", "damn": r"(?:god)?damn", "stupid": r"stupid", "idiot": r"idiot\w*", "dumb": r"dumb(?:ass)?", "crap": r"crap(?:py)?", "bitch": r"bitch\w*", "asshole": r"assholes?", "moron": r"morons?"}
GO_ON = {"continue": r"continue|go on|go ahead|keep going|proceed", "yes": r"yes|yep|yeah|yup|y", "devam": r"devam( et| edelim)?"}
ANY_ADDRESS = r"\b(?:" + "|".join(re.sub(r"\((?!\?)", "(?:", v) for v in ADDRESS.values()) + r")\b"
SECRET = re.compile(r"[\w\-+/=]{28,}|sk-|ghp_|xox|password|parola|sifre|şifre|token|secret|https?://|@", re.I)
GAP = 600  # seconds of silence that ends a working stretch


def config_dirs(extra=()):
    home, c = os.path.expanduser("~"), list(extra)
    if os.environ.get("CLAUDE_CONFIG_DIR"): c.append(os.environ["CLAUDE_CONFIG_DIR"])
    c += glob.glob(home + "/.claude*") + glob.glob(home + "/.config/claude*")
    for rc in (".zshrc", ".zprofile", ".zshenv", ".bashrc", ".bash_profile", ".config/fish/config.fish"):
        try: txt = open(os.path.join(home, rc), encoding="utf-8", errors="ignore").read()
        except OSError: continue
        for m in re.findall(r"CLAUDE_CONFIG_DIR[= ]+[\"']?([^\"'\s;]+)", txt): c.append(os.path.expanduser(os.path.expandvars(m)))
    out = []
    for d in c:
        d = os.path.realpath(os.path.expanduser(d))
        if d not in out and os.path.isdir(d) and (os.path.exists(d + "/history.jsonl") or os.path.isdir(d + "/projects")): out.append(d)
    return out


def load_prompts(dirs, year):
    rows, cmds, seen, images, sessions, last = [], collections.Counter(), set(), 0, {}, {}
    for d in dirs:
        try: f = open(d + "/history.jsonl", encoding="utf-8", errors="ignore")
        except OSError: continue
        with f:
            for line in f:
                try: x = json.loads(line); raw = (x.get("display") or "").strip(); t = x["timestamp"] / 1000
                except (ValueError, KeyError, TypeError, AttributeError): continue
                when, key = dt.datetime.fromtimestamp(t), (t, raw)
                if when.year != year or key in seen: continue
                seen.add(key); sessions.setdefault(x.get("sessionId"))  # None until a real prompt shows up
                m = re.match(r"^/[\w:-]+(?=\s|$)", raw)
                if m:
                    cmds[m.group(0)] += 1; raw = raw[m.end():].strip()  # what follows the command was typed too
                    if " " not in raw: continue
                if raw.startswith("!"): continue
                again = (x.get("sessionId"), raw); double = len(raw) > 12 and abs(t - last.get(again, 0)) < 2; last[again] = t
                if double: continue  # the same long prompt twice within two seconds is one prompt written twice
                images += len(re.findall(r"\[Image", raw))
                text = re.sub(r"\[(Pasted text|Image|\.\.\.Truncated text)[^\]]*\]", "", raw).strip()
                if text: rows.append((when, unicodedata.normalize("NFC", text))); sessions[x.get("sessionId")] = min(t, sessions[x.get("sessionId")] or t)
    return rows, cmds, images, sessions


def add_other_apps(rows, cmds, images, sessions, res, year):
    """The terminal is the only app that writes history.jsonl. Prompts from the desktop app and
    editors exist only in the transcripts, so take those from sessions the history does not know."""
    known = collections.defaultdict(list); sources = collections.Counter(terminal=len(rows)); seen = set(); first = None
    squash = lambda t: re.sub(r"\W+", "", t).lower()[:80]
    for w, t in rows: known[squash(t)].append(w.timestamp())
    for r in res:
        for u, sid, t, app, text, img in r["prompts"]:
            when, key = dt.datetime.fromtimestamp(t), (int(t), text)
            if sid in sessions and app == "cli" or when.year != year or u in seen or key in seen: continue  # a terminal chat can go on in another app
            seen.update((u, key)); m = re.search(r"<command-name>(/[\w:-]+)", text)
            if m:
                cmds[m.group(1)] += 1; a = re.search(r"<command-args>(.*?)</command-args>", text, re.S); text = a.group(1).strip() if a else ""
                if " " not in text: continue
            text = re.sub(r"<([a-z][\w-]*)>.*?</\1>|\[Image[^\]]*\]", "", text, flags=re.S).strip()
            if text.startswith("<") and ">" in text[:60]: continue
            images += img; n = squash(text)
            if not text or any(abs(k - t) < (3600 if sid in sessions else 120) for k in known.get(n, ())): continue
            rows.append((when, unicodedata.normalize("NFC", text)[:2000])); sources[app] += 1; first = min(first or when, when)  # longer than that is a paste, not typing
    rows.sort(key=lambda r: r[0])
    return images, dict(sources), first.isoformat() if first else None


def language_stats(rows):
    words, addr, raw_forms = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
    folded = [fold(t) for _, t in rows]
    for t in folded: words.update(re.findall(r"[^\W\d_]+", t))
    total = sum(words.values()) or 1
    pol = collections.Counter()
    for w, c in words.items():
        for table, out in ((ADDRESS, addr), (POLITE, pol)):
            for name, rx in table.items():
                if re.fullmatch(rx, w): out[name] += c; raw_forms[name][w] += c
    tics = {k: sum(len(re.findall(v[0], t)) for t in folded) for k, v in TICS.items()}
    ranked = sorted((k for k in tics if tics[k] >= 15), key=lambda k: -tics[k] / total * 1000 / TICS[k][1])
    sig = None
    a = [(k, c) for k, c in addr.most_common() if k != "claude" and c >= 20 and c / total >= .0003]
    p = [(k, c) for k, c in pol.most_common() if c >= 20 and c / total >= .0005]
    if a: sig = dict(kind="address", word=a[0][0], count=a[0][1])
    elif p: sig = dict(kind="polite", word=p[0][0], count=p[0][1])
    elif ranked: sig = dict(kind="tic", word=ranked.pop(0)); sig["count"] = tics[sig["word"]]
    if sig:
        rx = ADDRESS.get(sig["word"]) or POLITE.get(sig["word"])
        sig["rx"] = r"\b(?:%s)\b" % rx if rx else TICS[sig["word"]][0]
        sig["forms"] = [w for w, _ in raw_forms[sig["word"]].most_common(2)] or [sig["word"]]
    go = collections.Counter({k: sum(bool(re.fullmatch(rx, t.strip(" .!"))) for t in folded) for k, rx in GO_ON.items()})
    nope = sum(len(re.findall(r"\bnot working\b|\b(?:doesn|isn|didn)'?t work|\bstill (?:broken|fail)|\bcalismiyor", t)) for t in folded)
    return dict(words=total, address=addr.most_common(4), polite=sum(pol.values()), signature=sig, broken=nope,
                tics=[[k, tics[k]] for k in ranked[:5]], goon=list(go.most_common(1)[0]))


def slang_stats(rows):
    texts = [re.sub(r"\bLAN\b", "", t) for _, t in rows]; tr = [low(t) for t in texts]; en = [t.lower() for t in texts]; english = list(SLANG)[list(SLANG).index("fuck"):]
    c = collections.Counter({k: sum(len(re.findall(r"\b(?:%s)\b" % rx, t)) for t in (en if k in english else tr)) for k, rx in SLANG.items()})
    return dict(count=sum(c.values()), top=[[k, n] for k, n in c.most_common(5) if n])


def calendar_stats(rows, year):
    day = collections.Counter(w.date() for w, _ in rows)
    first, last = rows[0][0].date(), rows[-1][0].date()
    days = [first + dt.timedelta(i) for i in range((last - first).days + 1)]
    best, cur, gap, g = [], [], [], []
    for d in days:
        cur, g = (cur + [d], []) if day[d] else ([], g + [d])
        if len(cur) > len(best): best = cur
        if len(g) > len(gap): gap = g
    hours = collections.Counter(w.hour for w, _ in rows); months = collections.Counter(w.month for w, _ in rows)
    return dict(first=first.isoformat(), last=last.isoformat(), active=len(day), streak=len(best), gap=len(gap), gap_month=gap[0].month if gap else 0,
                pad=first.weekday(), days=[[day[d], "k" if d in set(best) else "a" if day[d] else "g" if d in set(gap) and len(gap) >= 5 else "", d.strftime("%d.%m")] for d in days],
                top=[[d.isoformat(), c] for d, c in day.most_common(3)], hours=[hours[i] for i in range(24)],
                months=[[m, months[m]] for m in range(first.month, last.month + 1)])


def text_stats(rows):
    caps = [t for _, t in rows if re.fullmatch(r"[^\W\d_a-zçğıöşü]+(?:[ !?.,]+[^\W\d_a-zçğıöşü]+)*[ !?.]*", t) and len(re.sub(r"\W", "", t)) > 8 and re.search("[AEIİOÖUÜ]", t)]
    first = next(((i, w, t) for i, (w, t) in enumerate(rows) if len(t) <= 160 and not SECRET.search(t)), None)
    n = sorted(len(t) for _, t in rows)
    return dict(prompts=len(rows), chars=sum(n), letters=sum(c.isalpha() for _, t in rows for c in t), median=n[len(n) // 2], shouts=len(caps), shout=min((c for c in caps if len(c) <= 18), key=len, default=None),
                first=dict(real=first[0] == 0, at=first[1].isoformat(), text=" ".join(first[2].split())) if first else None)


def _ts(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()

def _scan(args):
    path, start = args; prompts = []
    ev, out, use, lim, owners, human, origin, plain, sid = [], [], [], [], set(), False, False, False, None
    try: fh = open(path, "rb")
    except OSError: return None
    with fh:
        for line in fh:
            if b'"session-owner"' in line[:200]:
                try: owners.add(json.loads(line).get("accountUuid"))
                except ValueError: pass
                continue
            if b'"type":"assistant"' not in line and b'"type":"user"' not in line: continue
            try: d = json.loads(line); t = _ts(d["timestamp"])
            except (ValueError, KeyError, TypeError, AttributeError): continue
            if d.get("type") not in ("user", "assistant") or t < start: continue
            sid = d.get("sessionId") or sid; ev.append(t); u = d.get("uuid"); m = d.get("message") or {}; c = m.get("content") or []
            parts = [{"type": "text", "text": c}] if isinstance(c, str) else [x for x in c if isinstance(x, dict)]
            text = "\n".join(x.get("text") or "" for x in parts if x.get("type") == "text")
            if d["type"] == "user":
                kind = (d.get("origin") or {}).get("kind") if isinstance(d.get("origin"), dict) else None
                origin |= bool(kind); human |= kind == "human"
                if text and not d.get("isMeta") and not text.startswith("<") and d.get("entrypoint") in (None, "cli", "claude-vscode", "claude-desktop"): plain = True
                if text.startswith("[Request interrupted"): out.append((u, t, "interrupt", 1)); continue
                app = str(d.get("entrypoint") or "cli")
                typed = kind == "human" or (not kind and (app == "cli" or re.match(r"claude-(vscode|desktop|jetbrains)", app)))
                if typed and "subagents" not in path and not (d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary") or any(x.get("type") == "tool_result" for x in parts)):
                    prompts.append((u, sid, t, app, text, sum(x.get("type") == "image" for x in parts)))
                continue
            if d.get("isApiErrorMessage") or m.get("model") == "<synthetic>":
                if "limit" in text.lower(): lim.append((t, text[:300]))
                continue
            g = m.get("usage") or {}
            use.append((m.get("id") or u, t, sum(g.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")),
                        (g.get("cache_creation_input_tokens") or 0) + (g.get("output_tokens") or 0)))
            if text:
                s = fold(text)
                if re.search(r"\bhaklisin|you(?:'|’)?re (?:absolutely |totally )?right|you are right", s): out.append((u, t, "right", 1))
                n = len(re.findall(r"\b(?:it|that|this|everything|all of it) (?:now |all |really )?works\b|\bworks (?:now|again|correctly|fine|as expected)\b|\bworking now\b|\bcalisiyor\b(?! mu)", s)); n and out.append((u, t, "works", n))
                for w in re.findall(ANY_ADDRESS, s):
                    for name, rx in ADDRESS.items():
                        if re.fullmatch(rx, w): out.append((u, t, "echo:" + name, 1))
            for i, x in enumerate(parts):
                if x.get("type") == "tool_use": out.append((x.get("id") or "%s%d" % (u, i), t, "tool:" + str(x.get("name")), 1))
    return dict(prompts=prompts, sid=sid, sub="subagents" in path, human=human or (plain and not origin), ev=ev, out=out, use=use, lim=lim, owners={o for o in owners if o})


def tool_group(n):
    if n in ("Bash", "PowerShell"): return "commands"
    if n in ("Read", "NotebookRead"): return "reading"
    if n in ("Write", "Edit", "MultiEdit", "NotebookEdit"): return "writing"
    if n in ("Grep", "Glob", "LS", "ToolSearch"): return "searching"
    if n in ("WebSearch", "WebFetch"): return "web"
    if n in ("Agent", "Task", "SendMessage"): return "agents"
    if "chrome" in n.lower() or "browser" in n.lower() or "playwright" in n.lower(): return "browser"
    return "MCP" if n.startswith("mcp__") else None


def fastest_limit(lim, use):
    from zoneinfo import ZoneInfo
    wins = {}
    for t, x in lim:
        m = re.search(r"(?:5-hour|session) limit[^\n]*?resets?(?: at)? (\d+)(?::(\d+))?\s*(am|pm)(?: \(([^)]+)\))?", x, re.I)
        if not m or "monthly" in x: continue
        try: now = dt.datetime.fromtimestamp(t, ZoneInfo(m[4])) if m[4] else dt.datetime.fromtimestamp(t).astimezone()
        except Exception: now = dt.datetime.fromtimestamp(t).astimezone()  # Windows has no time zone database
        r = now.replace(hour=int(m[1]) % 12 + (12 if m[3].lower() == "pm" else 0), minute=int(m[2] or 0), second=0, microsecond=0)
        if r <= now: r += dt.timedelta(days=1)
        begin = r.timestamp() - 18000
        if begin < t and (begin not in wins or t < wins[begin]): wins[begin] = t
    if not wins: return None
    cost = {b: sum(u[3] for u in use if b <= u[1] <= t) for b, t in wins.items()}
    mid = sorted(cost.values())[len(cost) // 2]
    # A window that ended with little local usage was probably spent on another device: not a record.
    ok = [b for b in wins if cost[b] >= .5 * mid and cost[b] > 0]
    if not ok: return None
    b = min(ok, key=lambda b: wins[b] - b)
    return dict(minutes=max(1, round((wins[b] - b) / 60)), begin=dt.datetime.fromtimestamp(b).isoformat(), end=dt.datetime.fromtimestamp(wins[b]).isoformat(), hits=len(wins))


def scan_transcripts(dirs, year):
    y0 = dt.datetime(year, 1, 1).timestamp()
    files = {os.path.realpath(f) for d in dirs for f in glob.glob(d + "/projects/**/*.jsonl", recursive=True)}
    files = sorted((f for f in files if os.path.getmtime(f) >= y0), key=os.path.getsize, reverse=True)
    if not files: return []
    with Pool(max(2, min(5, (os.cpu_count() or 4) // 2))) as p: return [r for r in p.imap_unordered(_scan, [(f, y0) for f in files]) if r]


def covered_from(res, sessions):
    """First moment from which nearly all terminal sessions still have their transcript."""
    have = {r["sid"] for r in res}; bad = n = 0; start = 0; items = sorted(((t, s in have) for s, t in sessions.items() if t), reverse=True)
    for t, ok in items:
        n += 1; bad += not ok
        if n >= 10 and bad / n > .1: return start
        if ok: start = t
    return 0


def transcript_stats(res, year, sig, sessions):
    y1 = dt.datetime(year + 1, 1, 1).timestamp()
    # Old sessions are deleted after a while; a few leftovers must not stretch the window.
    allev = sorted(t for r in res if r["human"] and not r["sub"] for t in r["ev"] if t < y1)
    if not allev: return None
    start = max(allev[len(allev) // 100], min(covered_from(res, sessions), allev[-1])); days = math.ceil((allev[-1] - start) / 86400) or 1
    seen, C, tools = set(), collections.Counter(), collections.Counter(); sess = collections.defaultdict(set); usage = {}; lim = []; owners = set()
    for r in res:
        owners |= r["owners"]; lim += [x for x in r["lim"] if start <= x[0] < y1]
        for i, t, a, b in r["use"]:
            if start <= t < y1 and (i not in usage or a > usage[i][2]): usage[i] = (i, t, a, b)
        if not r["human"] or r["sub"]: continue
        sess[r["sid"]].update(t for t in r["ev"] if start <= t < y1)
        for (u, t, k), n in collections.Counter((u, t, k) for u, t, k, n in r["out"] for _ in range(n)).items():
            if not start <= t < y1 or (u, k) in seen: continue
            seen.add((u, k)); C[k if k.startswith("echo:") else k.split(":")[0]] += n
            if k.startswith("tool:") and tool_group(k[5:]): tools[tool_group(k[5:])] += n
    spans, longest, run = [], (0, 0), 0
    for ev in sess.values():
        ev = sorted(ev); act = 0
        if not ev: continue
        s = q = ev[0]
        for t in ev[1:] + [float("inf")]:
            if t - q > GAP: spans.append((s, q)); act += q - s; run = max(run, q - s); s = t
            q = t
        longest = max(longest, (act, ev[-1] - ev[0]))
    total = end = 0
    for a, b in sorted(spans):
        if b > end: total += b - max(a, end); end = b
    peak = cur = 0
    for _, v in sorted([(a, 1) for a, _ in spans] + [(b, -1) for _, b in spans]): cur += v; peak = max(peak, cur)
    tok = collections.Counter()
    for _, t, a, _ in usage.values(): tok[dt.datetime.fromtimestamp(t).date().isoformat()] += a
    return dict(days=days, hours=total / 3600, peak=peak, longest_h=longest[0] / 3600, longest_span_d=longest[1] / 86400, run_min=round(run / 60),
                right=C["right"], interrupt=C["interrupt"], works=C["works"], echo=C["echo:%s" % sig], tools=C["tool"], groups=tools.most_common(5),
                token_day=list(tok.most_common(1)[0]) if tok else None, limit=fastest_limit(lim, list(usage.values())), accounts=len(owners))


def analyze(year, extra=()):
    dirs = config_dirs(extra); rows, cmds, images, sessions = load_prompts(dirs, year)
    res = scan_transcripts(dirs, year); images, sources, other_from = add_other_apps(rows, cmds, images, sessions, res, year)
    if not rows: return None
    s = dict(year=year, sources=sources, other_from=other_from if len(rows) * .1 <= sum(n for k, n in sources.items() if k != "terminal") else None, dirs=len(dirs), images=images, commands=cmds.most_common(5), login=cmds["/login"])
    s.update(text_stats(rows)); s["lang"] = language_stats(rows); s["slang"] = slang_stats(rows); s["cal"] = calendar_stats(rows, year)
    s["log"] = transcript_stats(res, year, s["lang"]["signature"]["word"] if s["lang"]["signature"] else None, sessions)
    s["accounts"] = max(s["log"]["accounts"] if s["log"] else 0, sum(os.path.exists(d + "/history.jsonl") for d in dirs))
    return s
