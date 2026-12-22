"""End-to-end check on a real machine: installs the plugin with Claude Code, builds a page from made-up history, takes screenshots.
Usage: python tests/smoke.py <output folder>. Needs `claude` on PATH; Chrome is optional."""
import datetime as dt, glob, json, os, random, shutil, subprocess, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.abspath(sys.argv[1]); WIN = os.name == "nt"
os.makedirs(OUT, exist_ok=True); home = tempfile.mkdtemp(prefix="wrapped smoke "); env = dict(os.environ, HOME=home, USERPROFILE=home, PYTHONIOENCODING=""); env.pop("CLAUDE_CONFIG_DIR", None)

def run(*a, **k):
    print("$", *a, flush=True); r = subprocess.run(a, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, **k)
    print((r.stdout + r.stderr)[-1500:], flush=True)
    if r.returncode: sys.exit("FAILED with exit code %d" % r.returncode)
    return r.stdout

random.seed(3); year = dt.date.today().year; first = dt.datetime(year, 1, 1, 9); days = max((dt.datetime.now() - first).days, 1); rows = []
say = ["bro how do I exit vim", "bro it still doesn't work", "hmm wait, try again please", "continue", "actually bro look at this", "çok güzel, thanks 🎉", "/login", "/compact"]
for d in range(days):
    for _ in range(random.randint(1, 12)): rows.append(dict(display=random.choice(say), timestamp=(first + dt.timedelta(days=d, minutes=random.randint(0, 880))).timestamp() * 1000, sessionId="s%d" % d))
rows.sort(key=lambda r: r["timestamp"]); os.makedirs(home + "/.claude", exist_ok=True)
with open(home + "/.claude/history.jsonl", "w", encoding="utf-8") as f: f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)

claude = shutil.which("claude") or sys.exit("claude is not on PATH")
run(claude, "plugin", "validate", ROOT); run(claude, "plugin", "marketplace", "add", ROOT); run(claude, "plugin", "install", "wrapped@olympussuspects")
found = glob.glob(glob.escape(home) + "/.claude/plugins/cache/**/wrapped.py", recursive=True); script = os.path.normpath((found or sys.exit("installed script not found"))[0])

# The same way the skill runs it: through the shell Claude Code uses.
bash = r"C:\Program Files\Git\bin\bash.exe" if WIN else "bash"
for py in ("python3", "python", "py -3"):
    works = subprocess.run([bash, "-c", py + " --version"], capture_output=True, text=True); print(py, "->", (works.stdout + works.stderr).strip() or "nothing")
brief = json.loads(run(bash, "-c", 'python "%s" collect' % script)); copy = brief["copy_file"]
with open(copy, "w", encoding="utf-8") as f: json.dump(dict(title=["CHIEF", "BRO"], roast="Said “bro” all year. Çok güzel.", captions={}), f, ensure_ascii=False)
run(bash, "-c", 'python "%s" render --copy "%s" --no-open' % (script, copy))
if WIN: run("powershell", "-NoProfile", "-Command", 'python "%s" render --copy "%s" --no-open' % (script, copy))

page = os.path.join(home, "claude-wrapped", str(year), "wrapped.html"); html = open(page, encoding="utf-8").read()
assert "“bro”" in html and "Çok güzel" in html, "text got garbled"; shutil.copy(page, OUT)
stats = json.load(open(os.path.join(os.path.dirname(page), "stats.json"), encoding="utf-8")); want = sum(r["display"].count("bro") for r in rows)
assert stats["lang"]["signature"]["count"] == want, (stats["lang"]["signature"], want); print("bro count matches:", want)

chrome = next((c for c in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome") or "") if os.path.exists(c)), None)
if chrome:
    from pathlib import Path
    slides = html.count('class="s"') or html.count("<section")
    for n in sorted({1, 2, 4, 5, slides // 2, slides - 1}):
        png = os.path.join(OUT, "slide-%02d.png" % n)
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run", "--user-data-dir=" + os.path.join(home, "chrome"), "--window-size=1280,800", "--virtual-time-budget=5000", "--screenshot=" + png, Path(page).as_uri() + "?s=%d" % n], capture_output=True, timeout=60)
        assert os.path.exists(png), "no screenshot for slide %d" % n
    print("screenshots:", len(os.listdir(OUT)) - 1)
shutil.rmtree(home, ignore_errors=True); print("ALL GOOD")
