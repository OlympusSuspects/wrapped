import datetime as dt, json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SCRIPT = ROOT + "/plugins/wrapped/scripts/wrapped.py"
sys.path.insert(0, os.path.dirname(SCRIPT))
import analyze as A, wrapped as W

def ms(*a): return dt.datetime(*a).timestamp() * 1000
def iso(t): return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat().replace("+00:00", "Z")
def lines(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f: f.write("\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n{broken\n")
def night_owl(d, n=300):
    lines(d + "/history.jsonl", [dict(display="please fix the login and also check it", timestamp=ms(2026, 3 + i // 90, 1 + i % 28, 2, i % 60), sessionId="a") for i in range(n)])

def save(p, t):
    with open(p, "w", encoding="utf-8") as f: f.write(t)
def load(p):
    with open(p, encoding="utf-8") as f: return f.read()

class Wrapped(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.home = self.t.name; self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home); self.env.pop("CLAUDE_CONFIG_DIR", None)
    def tearDown(self): self.t.cleanup()
    def run_it(self, *a): return subprocess.run([sys.executable, SCRIPT, *a, "--year", "2026"], env=self.env, capture_output=True, text=True, encoding="utf-8")
    def stats(self): return json.loads(load(self.home + "/claude-wrapped/2026/stats.json"))

    def test_english_night_owl_gets_their_own_story(self):
        night_owl(self.home + "/.claude"); r = self.run_it("collect"); self.assertEqual(r.returncode, 0, r.stderr); b = json.loads(r.stdout)
        self.assertEqual(self.stats()["lang"]["signature"]["word"], "please"); self.assertIn("ni", b["facts"]); self.assertEqual(b["fallback"]["title"], ["NIGHT", "OWL"]); self.assertNotIn("kanka", r.stdout)
    def test_accounts_in_separate_folders_are_summed_once(self):
        night_owl(self.home + "/.claude"); night_owl(self.home + "/.claude-work", 0); lines(self.home + "/elsewhere/history.jsonl", [dict(display="hello", timestamp=ms(2026, 5, 5), sessionId="z")])
        lines(self.home + "/.claude-work/history.jsonl", [dict(display="hi", timestamp=ms(2026, 6, 6), sessionId="b")]); save(self.home + "/.zshrc", 'alias c2="CLAUDE_CONFIG_DIR=$HOME/elsewhere claude"\n'); os.name == "nt" or os.symlink(self.home + "/.claude", self.home + "/.claude-link")
        self.assertEqual(self.run_it("collect").returncode, 0); s = self.stats(); self.assertEqual((s["prompts"], s["accounts"]), (302, 3))
    def test_tiny_history_and_no_history(self):
        self.assertNotEqual(self.run_it("collect").returncode, 0); lines(self.home + "/.claude/history.jsonl", [dict(display="hello", timestamp=ms(2026, 5, 5), sessionId="z")])
        r = self.run_it("all", "--no-open"); self.assertEqual(r.returncode, 0, r.stderr)
    def test_slash_pastes_and_other_years_do_not_count(self):
        lines(self.home + "/.claude/history.jsonl", [dict(display=x, timestamp=ms(y, 5, 5, 1, i)) for i, (x, y) in enumerate([("/login", 2026), ("/plan look here", 2026), ("abc [Pasted text #1 +90 lines]", 2026), ("old", 2025), ("!ls", 2026)])])
        self.run_it("collect"); s = self.stats(); self.assertEqual((s["chars"], s["letters"], s["prompts"], s["login"]), (12, 11, 2, 1))
    def test_text_is_escaped_and_secrets_and_first_message_stay_out_of_brief(self):
        lines(self.home + "/.claude/history.jsonl", [dict(display=x, timestamp=ms(2026, 5, 5, 1, i)) for i, x in enumerate(["my password is hunter2", "</script><img src=x onerror=alert(1)>"])])
        r = self.run_it("collect"); self.assertNotIn("hunter2", r.stdout); self.assertNotIn("onerror", r.stdout); save(self.home + "/c.json", json.dumps(dict(title=["<b>X"], roast="__DATA__ ok", captions={"s1": "<i>hi</i>", "zz": "no"})))
        self.assertEqual(self.run_it("render", "--no-open", "--copy", self.home + "/c.json").returncode, 0); h = load(self.home + "/claude-wrapped/2026/wrapped.html"); self.assertNotIn("<img", h); self.assertNotIn("hunter2", h); self.assertIn("&lt;i&gt;hi", h); self.assertEqual(h.count("const D={"), 1)
    def test_desktop_and_editor_prompts_count_once(self):
        t0 = dt.datetime(2026, 12, 1, 12).timestamp(); d = self.home + "/.claude"
        def u(i, sid, text, app, **k): return dict(dict(type="user", uuid="%s%d" % (sid, i), sessionId=sid, timestamp=iso(t0 + i * 300), entrypoint=app, message=dict(content=text)), **k)
        lines(d + "/history.jsonl", [dict(display="bro terminal %d" % i, timestamp=(t0 + i * 300) * 1000, sessionId="cli") for i in range(30)])
        lines(d + "/projects/p/cli.jsonl", [u(i, "cli", "bro terminal %d" % i, "cli", origin=dict(kind="human")) for i in range(30)])
        desk = [u(i, "desk", "bro desktop %d" % i, "claude-desktop", origin=dict(kind="human")) for i in range(50)]
        lines(d + "/projects/p/desk.jsonl", desk + [u(90, "desk", "bro hook", "claude-desktop", isMeta=True), u(91, "desk", [dict(type="tool_result", content="bro")], "claude-desktop")]); lines(d + "/projects/p/desk-resumed.jsonl", desk)
        lines(d + "/projects/p/code.jsonl", [u(i, "code", [dict(type="text", text="<ide_opened_file>bro.py</ide_opened_file>"), dict(type="text", text="bro editor %d" % i)], "claude-vscode") for i in range(20)])
        lines(d + "/projects/p/robot.jsonl", [u(i, "robot", "bro robot %d" % i, "sdk-cli", promptSource="sdk") for i in range(40)])
        self.assertEqual(self.run_it("collect").returncode, 0); s = self.stats()
        self.assertEqual(s["sources"], {"terminal": 30, "claude-desktop": 50, "claude-vscode": 20}); self.assertEqual((s["lang"]["signature"]["word"], s["lang"]["signature"]["count"]), ("bro", 100))
    def test_go_on_forms_and_double_writes_count_once(self):
        t = ms(2026, 5, 5); rows = [("devam", 0), ("devam et", 60), ("devam", 120), ("bro bu ekrana bir bak", 200), ("bro bu ekrana bir bak", 201), ("bro bu ekrana bir bak", 900), ("[...Truncated text #1 +90 lines...] bro", 950)]
        lines(self.home + "/.claude/history.jsonl", [dict(display=x, timestamp=t + i * 1000, sessionId="a") for x, i in rows]); self.run_it("collect"); s = self.stats()
        self.assertEqual((s["lang"]["goon"], s["prompts"], dict(s["lang"]["address"])["bro"]), (["devam", 3], 6, 3))
    def test_terminal_chat_continued_on_the_desktop(self):
        t0 = dt.datetime(2026, 12, 1, 12).timestamp(); d = self.home + "/.claude"
        lines(d + "/history.jsonl", [dict(display="bro first", timestamp=t0 * 1000, sessionId="s")])
        lines(d + "/projects/p/s.jsonl", [dict(type="user", uuid="u%d" % i, sessionId="s", timestamp=iso(t0 + 1 + i * 9), entrypoint=a, origin=dict(kind="human"), message=dict(content=x)) for i, (a, x) in enumerate([("cli", "bro first"), ("claude-desktop", "bro second"), ("claude-desktop", "bro third")])])
        self.run_it("collect"); self.assertEqual(self.stats()["sources"], {"terminal": 1, "claude-desktop": 2})
    def test_command_only_terminal_session_counts_once(self):
        t0 = dt.datetime(2026, 12, 1, 12).timestamp(); d = self.home + "/.claude"
        lines(d + "/history.jsonl", [dict(display="/login", timestamp=t0 * 1000, sessionId="c"), dict(display="bro hello there", timestamp=t0 * 1000 + 9000, sessionId="s")])
        lines(d + "/projects/p/c.jsonl", [dict(type="user", uuid="u", sessionId="c", timestamp=iso(t0 + 1), entrypoint="cli", message=dict(content="<command-name>/login</command-name><command-args></command-args>"))])
        self.run_it("collect"); self.assertEqual((self.stats()["login"], self.stats()["prompts"]), (1, 1))
    def test_bad_words_ignore_innocent_lookalikes(self):
        n = lambda *t: A.slang_stats([(None, x) for x in t])["count"]
        self.assertEqual(n("sık sık sikinti", "my lan server", "LAN party", "amq broker", "cherry pick picture", "the game got stuck", "dumbbell bokken", "defold engine", "scrap the class", "assets", "am I right", "damnation"), 0)
        self.assertEqual(n("what the FUCK", "this shit again", "WTF", "you idiot", "bullshit", "stupid bug", "ya aptal misin", "SİKTİR"), 8)
    def test_bad_words_are_censored_on_the_page(self):
        lines(self.home + "/.claude/history.jsonl", [dict(display="hello there", timestamp=ms(2026, 5, 4), sessionId="a")] + [dict(display="this is stupid again", timestamp=ms(2026, 5, 5, 1, i), sessionId="a") for i in range(5)])
        self.run_it("all"); page = load(self.home + "/claude-wrapped/2026/wrapped.html"); self.assertIn("s████d", page); self.assertNotIn("stupid", page)
    def test_bad_copy_falls_back(self):
        lines(self.home + "/.claude/history.jsonl", [dict(display="hello", timestamp=ms(2026, 5, 5))]); self.run_it("collect"); s = self.stats()
        for bad in ([], "x", dict(title=5, roast=3), dict(title=["AVERYLONGTITLELINE"], captions=[1])): self.assertEqual(W.clean_copy(bad, s)["title"], ["NIGHT", "OWL"])
    def test_transcripts(self):
        t0 = dt.datetime(2026, 12, 1, 12).timestamp(); d = self.home + "/.claude"; lines(d + "/history.jsonl", [dict(display="bro look", timestamp=(t0 + i) * 1000) for i in range(60)])
        def u(i, t): return dict(type="user", uuid="u%s" % i, sessionId="s", timestamp=iso(t), origin=dict(kind="human"), message=dict(content="bro look"))
        def a(i, t, text="You're right bro, it works now.", **k): return dict(dict(type="assistant", uuid="a%s" % i, sessionId="s", timestamp=iso(t), message=dict(id="m%s" % i, model="x", usage=dict(input_tokens=10, output_tokens=5), content=[dict(type="text", text=text), dict(type="tool_use", id="t%s" % i, name="Bash", input={})])), **k)
        ev = [u(0, t0), a(0, t0 + 300), u(1, t0 + 600), a(1, t0 + 7200), a(2, t0 + 7500)]; reset = dt.datetime.fromtimestamp(t0 - 1800 + 18000)
        ev.append(a(9, t0 + 7600, "You've hit your 5-hour limit · resets %s" % reset.strftime("%I:%M%p").lower().lstrip("0"), isApiErrorMessage=True))
        lines(d + "/projects/p/s.jsonl", ev); lines(d + "/projects/p/resumed-copy.jsonl", ev)
        self.assertEqual(self.run_it("collect").returncode, 0); g = self.stats()["log"]
        self.assertEqual((g["right"], g["echo"], g["works"], g["tools"]), (3, 3, 3, 3)); self.assertEqual(g["token_day"][1], 45); self.assertAlmostEqual(g["hours"], 1000 / 3600, 2); self.assertEqual(g["limit"]["minutes"], 157); self.assertEqual(g["peak"], 1)

if __name__ == "__main__": unittest.main()
