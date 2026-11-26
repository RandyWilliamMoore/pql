import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["PYTHONPATH"] = ROOT + os.pathsep + os.environ.get("PYTHONPATH", "")
_root = ROOT
import pql

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def err(text):
    try:
        pql.compile_pql(text)
    except pql.PQLError as e:
        return e
    return None


EXAMPLES = [
    "∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high] → table",
    "SIMP ∘ SUM(@notes.md)[len≤100w, aud=\"a 10 year old\"] ▷ TRANS[lang=es]",
    "$s := SUM(@a.md)\n$t := SUM(@b.md)\nCMP($s, $t)[by=speed|cost] → yn",
    "∃ f ∈ @docs/*.md : CHK(f)[\"mentions a deadline\"]",
    "CTX(\"we ship Friday\") ▷ ROLE(\"a strict editor\") ▷ REV(@plan.md)[depth=3, cite] → table",
    "PLAN(_)[n≤7, keep=budget] -- a comment",
]

for ex in EXAMPLES:
    a, b = pql.compile_pql(ex), pql.compile_pql(ex)
    check(f"deterministic: {ex[:40]}", a == b)
pql.LIB = pql.load_library()
check("deterministic across a library reload", all(pql.compile_pql(e)["prompt"] == pql.compile_pql(e)["prompt"] for e in EXAMPLES))

pairs = [("∀ f ∈ @src/*.py : REV(f)[sev≥high] → table", "each f in @src/*.py : review(f)[sev>=high] -> table"),
         ("SIMP ∘ SUM(@a.md)", "SIMP << summarize(@a.md)"),
         ("SUM(@a.md) ▷ SIMP", "SUM(@a.md) |> SIMP"),
         ("SUM(@a.md) ▷ SIMP", "SUM(@a.md) >> simplify"),
         ("∃ x ∈ @a/* : CHK(x)", "any x in @a/* : check(x)")]
for m, a in pairs:
    check(f"ASCII = math: {a}", pql.compile_pql(m)["prompt"] == pql.compile_pql(a)["prompt"])

r = pql.compile_pql("SIMP ∘ SUM(@a.md)")
check("f ∘ g runs g first", r["steps"] == [["SUM", "SIMP"]], r["steps"])
check("∘ equals ▷ reversed", r["prompt"] == pql.compile_pql("SUM(@a.md) ▷ SIMP")["prompt"])

for ex in EXAMPLES:
    c = pql.compile_pql(ex)["canonical"]
    check(f"canonical compiles the same: {ex[:30]}", pql.compile_pql(c)["prompt"] == pql.compile_pql(ex)["prompt"], c)
    check(f"canonical is stable: {ex[:30]}", pql.compile_pql(c)["canonical"] == c, c)

p = pql.compile_pql("∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high, len≤5i] → table")["prompt"]
for bit in ("each item (f)", "`src/*.py`", "Focus on: bugs.", "severity at least high", "at most 5 items", "a markdown table"):
    check(f"prompt says {bit!r}", bit in p, p)
p = pql.compile_pql('CMP(@C:\\x\\a.txt, @"my file.md")[by=speed|cost, "Be blunt."]')["prompt"]
check("Windows path and quoted path", "`C:\\x\\a.txt`" in p and "`my file.md`" in p, p)
pw = pql.compile_pql(r'DO["read C:\work\proj\m.pql, say \"hi\" and \\ once"]')["prompt"]
check("backslashes in a string survive (Windows path); only \\\" \\' \\\\ are escapes",
      r'Read C:\work\proj\m.pql, say "hi" and \ once' in pw, pw)
src = r'R1 ⊢ "at C:\temp\x" ⇒ □ DO["go"]'
c = pql.compile_pql(src)
check("rule 'when' with backslashes round-trips through canonical",
      r"C:\temp\x" in c["prompt"] and pql.compile_pql(c["canonical"])["prompt"] == c["prompt"], c["canonical"])
check("alternatives read as 'or'", "Judge by: speed or cost." in p, p)
check("free instruction, no double period", "Be blunt." in p and "Be blunt.." not in p, p)
p = pql.compile_pql("$s := SUM(@a.md)\nCMP($s, @b.md)")["prompt"]
check("variables become named results", "Call this result R1" in p and "result R1 and the file `b.md`" in p, p)
check("default output comes from the last verb", "a markdown table" in pql.compile_pql("SUM(@a) ▷ CMP(@b)")["prompt"])
check("word alias works", pql.compile_pql("summarize(@a)")["steps"] == [["SUM"]])
check("hyphen word alias works", pql.compile_pql("root-cause(@a)")["steps"] == [["WHY"]])
check("verb then -> with no space", pql.compile_pql("SUM(@a)->list")["prompt"].endswith("no preamble."))

e = err("REVU(@x)")
check("unknown verb suggests", e and "did you mean REV" in str(e) and e.col == 1, str(e))
e = err('R ⊢ □ LATER\nLATER(a) ≜ DO["x"]')
check("macro used above its ≜ line names the line", e and "defined further down (line 2)" in str(e) and "unknown verb" not in str(e), str(e))
e = err('A ≜ DO["x"] ▷ A\nR ⊢ □ A')
check("macro calling itself says so", e and "inside its own definition" in str(e) and e.col == 15, str(e))
e = err('R ⊢ □ FOO\nBAR ≜ DO["x"]')
check("a truly unknown name is still 'unknown verb'", e and "unknown verb 'FOO'" in str(e), str(e))
e = err("REV(@x) → banana")
check("unknown output type", e and "unknown output type" in str(e), str(e))
e = err("REV(f)")
check("unbound name", e and "isn't defined here" in str(e), str(e))
e = err("CMP($nope, @a)")
check("variable used before defined", e and "used before it is defined" in str(e), str(e))
e = err("REV(@a")
check("missing bracket", e is not None, str(e))
check("missing bracket names what to type and why", e and "expected ')'" in str(e) and "isn't closed" in str(e), str(e))
e = err('DO["a" ▷ CHK["b"]')
check("unclosed [ before ▷ says expected ']'", e and "expected ']'" in str(e) and "rb" not in str(e), str(e))
e = err('CHK["a"] ▷ ')
check("dangling ▷ says a step is missing", e and "a step is missing after '▷'" in str(e), str(e))
e = err("each x CHK")
check("no raw token kinds in parse errors", e and "'in'" in str(e) and "expected in " not in str(e), str(e))
e = err("REV(@a) %")
check("bad character", e and "unexpected character" in str(e), str(e))
check("empty input", err("   ") is not None)
check("unknown modifier warns, doesn't fail", pql.compile_pql("SUM(@a)[mood=happy]")["warnings"])

lib = pql.library()
codes = [v["verb"] for v in lib["verbs"]]
check("verb codes unique", len(codes) == len(set(codes)))
words = [v["word"] for v in lib["verbs"]]
check("verb words unique", len(words) == len(set(words)))
check("every verb's category exists", all(v["cat"] in lib["categories"] for v in lib["verbs"]))
check("every verb's output type exists", all(v["out"] is None or v["out"] in lib["outputs"] for v in lib["verbs"]))
check("every verb compiles", all(pql.compile_pql(f"{c}(@x)") for c in codes))
check("at least 50 verbs", len(codes) >= 50, len(codes))

for ex in EXAMPLES + ["REV(@a) %", "SUM[", '"unclosed']:
    sp = pql.highlight(ex)
    check(f"highlight never fails, spans in order: {ex[:30]}", all(a[1] <= b[0] for a, b in zip(sp, sp[1:])) and all(x[0] < x[1] for x in sp))
hl = {a: c for a, c in ((x, y) for x, y in ((("∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high] → table")[s[0]:s[1]], s[2]) for s in pql.highlight("∀ f ∈ @src/*.py : REV(f)[bugs, sev≥high] → table")))}
check("highlight classes", hl["REV"] == "verb" and hl["sev"] == "mod" and hl["bugs"] == "mod" and hl["table"] == "out" and hl["@src/*.py"] == "path" and hl["∀"] == "sym", hl)
fl = pql.compile_pql("$s := SUM(@a.md)\nCMP($s, @b.md)[by=speed|cost] → yn")["flow"]
check("flow: one box per statement and step", len(fl) == 2 and [s["verb"] for s in fl[1]["steps"]] == ["CMP"] and fl[0]["assign"] == "$s" and fl[1]["out"]["type"] == "yn")
check("flow: compose runs right to left", [s["verb"] for s in pql.compile_pql("SIMP ∘ SUM(@a)")["flow"][0]["steps"]] == ["SUM", "SIMP"])
check("flow: plain summary", pql.compile_pql("∀ f ∈ @src/*.py : REV(f) → table")["flow"][0]["says"].startswith("For each f in src/*.py: review f"))

V2 = ["(SUM ▷ SIMP) ‖ RISK(@plan.md) ▷ MRG", "(FIX ▷ TEST) ↻ \"all tests pass\"", "REV(@a) ↻ 3", "CHK(@a)[\"has tests\"] ? REV : TEST",
      "CHK(@a) ? SUM", "AUDITALL(x) ≜ REV(x)[bugs] ▷ FIX ▷ TEST\nAUDITALL(@app.py)[sev≥high] → table", "⟦deep⟧ ≜ DCMP ▷ ABS\n⟦deep⟧(@p.md)",
      "SWEEP(x) ::= REV(x)\neach f in @src/*.py : SWEEP(f) -> table", "RUBRIC(@problem.md)", "MASTER(@topic.md)", "BOTHSIDES(@essay.md)",
      "(A1(x) ≜ SUM(x))", ]
for ex in V2[:-1]:
    r = pql.compile_pql(ex)
    check(f"v0.2 compiles and round-trips: {ex[:40]}", pql.compile_pql(r["canonical"])["prompt"] == r["prompt"] and pql.compile_pql(r["canonical"])["canonical"] == r["canonical"])
check("‖ makes labelled branches", "1a.1. Summarize" in pql.compile_pql(V2[0])["prompt"] and "1b.1. Risks" in pql.compile_pql(V2[0])["prompt"])
check("↻ until is capped", "at most 10 rounds" in pql.compile_pql(V2[1])["prompt"])
check("↻ n", "Repeat these 3 times" in pql.compile_pql(V2[2])["prompt"])
check("? : if/else", "If the step before answered yes" in pql.compile_pql(V2[3])["prompt"] and "Otherwise, do:" in pql.compile_pql(V2[3])["prompt"])
check("? without else stops", "Otherwise, stop here" in pql.compile_pql(V2[4])["prompt"])
r = pql.compile_pql(V2[5])
check("a macro expands with its input and the call's modifiers on its last step", r["steps"] == [["REV", "FIX", "TEST"]] and "file `app.py`" in r["prompt"]
      and r["prompt"].index("severity at least high") > r["prompt"].index("Tests (TEST)"))
check("a macro takes the name of a verb? no", (err("REV(x) ≜ SUM(x)") is not None) and "already a verb" in str(err("REV(x) ≜ SUM(x)")))
check("a macro given too many inputs is an error", "takes 1 input" in str(err("M(x) ≜ SUM(x)\nM(@a, @b)")))
check("library macros expand", pql.compile_pql("RUBRIC(@p.md)")["steps"] == [["DCMP", "ANLG", "BOUND", "WORK", "FIRST"]])
check("↻ count must be 1-100", err("REV ↻ 0") is not None and err("REV ↻ 101") is not None)
check("flow nodes for the new forms", [n["kind"] for n in pql.compile_pql(V2[0])["flow"][0]["steps"]] == ["par", "verb"]
      and pql.compile_pql(V2[1])["flow"][0]["steps"][0]["kind"] == "loop" and pql.compile_pql(V2[3])["flow"][0]["steps"][1]["kind"] == "if"
      and pql.compile_pql(V2[5])["flow"][1]["steps"][0]["kind"] == "macro" and "define" in pql.compile_pql(V2[5])["flow"][0])
check("old one-step lines didn't change shape", pql.compile_pql("SUM(@a)")["prompt"].startswith("Task: summarize.\nStep:\n1. Summarize (SUM): [on the file `a`]"))

import json
lib2 = json.load(open(os.path.join(ROOT, "pql", "stdlib.json"), encoding="utf-8"))
check("v0.2 library: 150+ verbs", len(lib2["verbs"]) >= 150, len(lib2["verbs"]))
check("macro names aren't verb names", not any(k in pql.LIB["by_name"] for k in lib2["macros"]))
check("every macro compiles", all(pql.compile_pql(f"{k}(@x)") for k in lib2["macros"]))
check("every syntax example compiles", all(pql.compile_pql(x["ex"]) for x in lib2["syntax"]))
check("new outputs exist for every verb", all(v["out"] is None or v["out"] in lib2["outputs"] for v in lib2["verbs"]))
import glob as _g
import re as _re
_RC = pql.reference()
import tempfile

import bench
T = lambda p, c, v="": bench.run_test({"pql": p, "check": c, "value": v})["pass"]
check("bench: compiles", T("SUM(@a)", "compiles") and not T("REVU(@a)", "compiles"))
check("bench: error", T("REVU(@a)", "error", "did you mean") and not T("SUM(@a)", "error"))
check("bench: has/lacks", T("SUM(@a)[lang=es]", "has", "es") and not T("SUM(@a)", "has", "zzz") and T("SUM(@a)", "lacks", "zzz"))
check("bench: same", T("summarize(@a)", "same", "SUM(@a)") and not T("SUM(@a)", "same", "REV(@a)"))
check("bench: tidy", T("summarize(@a)", "tidy", "SUM(@a)") and not T("SUM(@a)", "tidy", "REV(@a)"))
check("bench: steps", T("SIMP ∘ SUM(@a)", "steps", "SUM |> SIMP") and not T("SIMP ∘ SUM(@a)", "steps", "SIMP ▷ SUM"))
check("bench: tokens", T("SUM(@a)", "tokens≤", "500") and not T("SUM(@a)", "tokens≤", "1") and not T("SUM(@a)", "tokens≤", "abc"))
check("bench: warns", T("SUM(@a)[mood=x]", "warns") and not T("SUM(@a)", "warns"))
check("bench: unknown check fails", not T("SUM(@a)", "banana"))
check("bench: prompt snapshot", T("SUM(@a)", "prompt", pql.compile_pql("SUM(@a)")["prompt"]) and not T("SUM(@a)", "prompt", "x"))
check("bench: lock-in makes it pass", all(T("SIMP ∘ SUM(@a)[len≤9w]", c, bench.lock_value({"pql": "SIMP ∘ SUM(@a)[len≤9w]", "check": c}))
                                          for c in ("tidy", "prompt", "tokens≤", "steps")) and T("REVU(@a)", "error", bench.lock_value({"pql": "REVU(@a)", "check": "error"})))
check("bench: every check has a sentence", set(bench.SAYS) == set(bench.CHECKS))
check("bench: starter suite passes", all(bench.run_suite(s["tests"])["passed"] == len(s["tests"]) for s in bench.list_suites() if s["name"] == "starter"))

import re
r = pql.compile_pql('X1 ⊢ "a file is deleted" ⇒ □ LOG ▷ TELL')
check("rule: parsed and rendered first", r["prompt"].startswith("Standing rules") and "Rule X1, when a file is deleted: always" in r["prompt"], r["prompt"])
check("rule: never form", "never do any of these" in pql.compile_pql('X2 ⊢ ¬ DO["guess"]')["prompt"])
check("rule: ASCII = math", pql.compile_pql('X1 |- "t" => always LOG')["prompt"] == pql.compile_pql('X1 ⊢ "t" ⇒ □ LOG')["prompt"])
c = pql.compile_pql('X1 ⊢ "t" ⇒ □ LOG ▷ TELL')["canonical"]
check("rule: canonical round trip", pql.compile_pql(c)["canonical"] == c, c)
check("rule: no task yet says wait", "wait for the task" in pql.compile_pql("X1 ⊢ □ LOG")["prompt"])
check("rule: ¬ only at the start", err('X1 ⊢ □ LOG ¬ TELL') is not None)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

import hashlib, tempfile

_w = pql.compile_pql('WRITE[to="SANDBOX/out.md"]')["prompt"]
check("WRITE: writes to the named file only", "The file: SANDBOX/out.md." in _w and "Change no other file" in _w and "save" not in _w.lower(), _w)

_g = pql.compile_pql('GIVEN["the sandbox was re-copied from REAL"] ▷ DO["read notes.md"]')["prompt"]
check("GIVEN: a fact, not an action", "known fact" in _g and "do nothing because of it alone" in _g and "the sandbox was re-copied from REAL" in _g, _g)
_o = pql.compile_pql('JOB ≜ GOAL["Pocket Internet"] ▷ DO["take the next roadmap step"]\nJOB')["prompt"]
check("GOAL: an aim, not a step", "aim the steps serve" in _o and "It is not a step" in _o and "Pocket Internet" in _o and "Take the next roadmap step" in _o, _o)
_o = pql.compile_pql('RUN ≜ DO["do the step"] ▷ SETTLE ▷ WRITE[to="SANDBOX/result.md"]\nRUN')["prompt"]
check("SETTLE: no background task left, not ended on a notice", "background task" in _o and "outlive the run" in _o and "notice" in _o and _o.index("Do the step") < _o.index("background task") < _o.index("result.md"), _o)
check("SETTLE names Monitor watchers and tail -f", "Monitor watchers" in _o and "tail -f" in _o, _o)
_o = pql.compile_pql('B2 ⊢ "outside the job" ⇒ □ STOP ▷ DO["write why in notes.md"]')["prompt"]
check("STOP: stop the work, only the steps after it, no way around", "Stop here" in _o and "steps this rule names after it" in _o and "way around" in _o and _o.index("Stop here") < _o.index("Write why"), _o)
_s = pql.suggest('X ⊢ □ DO["stop"]\nY ⊢ □ DO["stop polling the test"]\nZ ⊢ □ DO["stop only for a failed step"]')
check("--suggest offers STOP for DO[stop], not for 'stop polling' or 'stop only for'", [h.get("verb") for h in _s if h.get("verb") == "STOP"] == ["STOP"], _s)
_o = pql.compile_pql('LONG ≜ BG[focus="a benchmark", to="SANDBOX/bench.json"]\nLONG')["prompt"]
check("BG: named background process, results file named, run ends, next run reads, never re-runs", "named so it can be found later" in _o and "SANDBOX/bench.json" in _o and "end the run" in _o and "next run reads" in _o and "never starts" in _o, _o)
_g = pql.suggest('A ⊢ □ DO["merge files into one layer only once verified to work together"]\nB ⊢ □ DO["merge the two lists"]\n'
                 'C ⊢ □ DO["fix nothing unless he asked"]\nD ⊢ □ DO["fix the bug; check it until it passes"]')
check("--suggest marks gated hits (only once / unless / until), not plain ones; a ';' part is judged on its own text",
      [(h["verb"], h.get("gate")) for h in _g] == [("MRG", "only once"), ("MRG", None), ("FIX", "unless"), ("FIX", None), ("CHK", "until")], _g)
_g2 = pql.suggest('A ⊢ □ DO["refactor when 3+ cases share the cause"]\nB ⊢ □ DO["fix it if the test fails"]\n'
                  'C ⊢ □ DO["check if it works"]\nD ⊢ □ DO["refactor the parser"]')
check("--suggest marks plain when/if conditions as gated; 'check if' (whether) and plain steps are not",
      [(h["verb"], h.get("gate")) for h in _g2] == [("REFAC", "when"), ("FIX", "if"), ("CHK", None), ("REFAC", None)], _g2)
_gp = pql.compile_pql('DR9 ⊢ "files are verified to work together" ⇒ □ MRG["files into one layer"]')
check("the guard form the gate note offers compiles with no warnings", "Merge" in _gp["prompt"] and not _gp.get("warnings"), _gp)
_gn = pql.suggest('R31 ⊢ ¬ DO["pay for any tool; read terms before calling it free"]\nX ⊢ □ DO["pay up; read the terms"]\n'
                  'Y ⊢ □ A ▷ ¬ DO["fix it; check the log"]\nZ ⊢ ¬ DO["fix the typo"]')
check("--suggest marks ';' parts under a ¬ rule (split out they'd read as never-VERB); □ parts and first parts aren't",
      [(h["line"], h["verb"], h.get("neg")) for h in _gn] == [(1, "READ", True), (2, "READ", None), (3, "FIX", None), (3, "CHK", True), (4, "FIX", None)], _gn)
_s = pql.suggest('X ⊢ □ DO["start the benchmark in the background, results to a file"]')
check("--suggest offers BG for 'start ... in the background'", any(h.get("verb") == "BG" for h in _s), _s)
_o = pql.compile_pql('SN ⊢ □ APPEND[to="SANDBOX/notes.md", focus="## Needs your yes"]')["prompt"]
check("APPEND: end of the named file, earlier lines kept, heading honored", "end of one file" in _o and "never rewrite, reorder or drop earlier lines" in _o and "SANDBOX/notes.md" in _o and "Needs your yes" in _o and "Write it to" not in _o, _o)
_s = pql.suggest('X ⊢ □ DO["notes, todos, asks → SANDBOX/notes.md"]\nY ⊢ □ DO["add the result to SANDBOX/notes.md under ## Done"]\nZ ⊢ □ DO["appendix: see the doc"]\nW ⊢ □ DO["every new result → SANDBOX/race_results.json"]')
check("--suggest offers APPEND for '→ notes.md', 'add ... to X.md' and '→ X.json', not for 'appendix'", [h["line"] for h in _s if h.get("verb") == "APPEND"] == [1, 2, 4], _s)
_o = pql.compile_pql('R ⊢ "a new result" ⇒ □ APPEND[to="SANDBOX/race_results.json"]')["prompt"]
check("APPEND: .json files get one new top-level list entry, stay valid JSON", "top-level list" in _o and "valid JSON" in _o and "race_results.json" in _o, _o)
_o = pql.compile_pql('S0 ⊢ "every run" ⇒ □ READ["SANDBOX/notes.md"] ▷ DO["build on it"]')["prompt"]
check("READ: file read in full now, before the next step, not from memory", "SANDBOX/notes.md" in _o and "in full" in _o and "not from memory" in _o and "don't guess" in _o and _o.index("SANDBOX/notes.md") < _o.index("Build on it"), _o)
_w = pql.compile_pql('SB ⊢ ¬ (DO["edit shared code"] ▷ TELL["Sam"])')["warnings"]
_w1 = pql.compile_pql('SB ⊢ ¬ DO["edit shared code"]')["warnings"]
check("¬ over a multi-step group warns; one step doesn't", any("¬ covers all 2 steps" in w for w in _w) and not _w1, (_w, _w1))
_nb = pql.compile_pql('H3 ⊢ ¬ DO["use back doors"] ▷ DO["build our own"]')
_nm = pql.compile_pql('M ≜ DO["a"] ▷ DO["b"]\nR ⊢ ¬ M ▷ LOG')
check("rule ¬ A ▷ B: only A banned, B ordered, no warning; same as □ ¬ A ▷ B",
      "always do these steps" in _nb["prompt"] and "NEVER (¬ DO), at any point in these steps: Use back doors" in _nb["prompt"]
      and not _nb["warnings"] and _nb["canonical"] == pql.compile_pql('H3 ⊢ □ ¬ DO["use back doors"] ▷ DO["build our own"]')["canonical"]
      and "never do any of these" in _nm["prompt"], (_nb["prompt"], _nb["warnings"], _nm["prompt"]))
_wc = [pql.compile_pql(x)["warnings"] for x in ('SB ⊢ ¬ DO["a"] ‖ DO["b"]', 'SB ⊢ ¬ CHK["a"] ? DO["b"] : DO["c"]', 'M ≜ DO["a"] ▷ DO["b"]\nSB ⊢ ¬ M')]
_w2 = pql.compile_pql('M ≜ DO["a"]\nSB ⊢ ¬ M')["warnings"]
check("¬ over ‖, ? : or a multi-step macro warns too", all(any("¬ covers all" in w for w in ws) for ws in _wc) and not any("¬ covers" in w for w in _w2), (_wc, _w2))
_d = pql.compile_pql('R1 ⊢ □ LOG\nR1 ⊢ □ BACKUP\nFOO ≜ LOG\nFOO ≜ BACKUP\nFOO')["warnings"]
_d0 = pql.compile_pql('R1 ⊢ □ LOG\nR2 ⊢ □ BACKUP\nFOO ≜ LOG\nFOO')["warnings"]
check("duplicate rule id / macro name warns; distinct ones don't", any("rule R1 is defined twice" in w for w in _d)
      and any("macro FOO is defined twice" in w for w in _d) and not any("twice" in w for w in _d0), (_d, _d0))
_e = [pql.compile_pql(x)["warnings"] for x in ('R ⊢ □ DO[""]', 'R ⊢ "" ⇒ □ LOG', 'R ⊢ □ LOG\nR2 ⊢ □ CHK[focus=" "]', 'SUM(@"")')]
_e0 = pql.compile_pql('R ⊢ "a" ⇒ □ DO["x"] ▷ CHK[focus="y"]')["warnings"]
check("empty quoted text warns (step, trigger, modifier, path) with its line", all(any("empty" in w for w in ws) for ws in _e)
      and any("line 2: empty text" in w for w in _e[2]) and any("empty path" in w for w in _e[3]) and not _e0, (_e, _e0))
_u = pql.compile_pql('M ≜ CHK["a"]\nR1 ⊢ □ DO["x"]')["warnings"]
_u0 = pql.compile_pql('M ≜ CHK["a"]\nN ≜ M ▷ LOG\nR1 ⊢ □ N')["warnings"]
_u1 = pql.compile_pql('USE "common.pql"\nR1 ⊢ □ DO["x"]', os.path.join(ROOT, "examples"))["warnings"]
_u2 = pql.compile_pql(open(os.path.join(ROOT, "examples", "common.pql"), encoding="utf-8").read(), os.path.join(ROOT, "examples"))["warnings"]
check("unused macro warns; used, nested-used, USE-imported don't; the example file has none",
      any("macro M is defined but nothing uses it" in w for w in _u)
      and not any("nothing uses" in w for w in _u0 + _u1 + _u2), (_u, _u0, _u1, [w for w in _u2 if "nothing uses" in w]))
_twice = [f for f in (os.path.join(ROOT, "examples", "common.pql"), os.path.join(ROOT, "examples", "rules.pql")) if any("twice" in w for w in pql.compile_pql(open(f, encoding="utf-8").read(), os.path.join(ROOT, "examples"))["warnings"])]
check("the example files have no reused rule ids or macro names", not _twice, _twice)
_n = pql.compile_pql('R1 ⊢ □ DO["small first"] ▷ ¬ DO["poll the test"] ▷ CHK["it passes"]')
check("¬ step: one step banned, the others kept, no warning", "2. NEVER (¬ DO), at any point in these steps: Poll the test" in _n["prompt"]
      and "1. Do (DO)" in _n["prompt"] and "3. Check (CHK)" in _n["prompt"] and not _n["warnings"], _n)
check("¬ step: canonical round-trips", pql.compile_pql(_n["canonical"])["canonical"] == _n["canonical"] and "▷ ¬ DO" in _n["canonical"], _n["canonical"])
check("¬ step: ASCII 'never' works too", "NEVER (¬ DO)" in pql.compile_pql('DO["a"] ▷ never DO["b"]')["prompt"])
check("¬ step: only on one verb step (not a group or a macro, no ¬¬)", all(err(s) is not None for s in ('DO["a"] ▷ ¬ (DO["b"])', 'DO["a"] ▷ ¬ ¬ DO["b"]', 'F ≜ LOG\nDO["a"] ▷ ¬ F')))
_ns = pql.compile_pql('R1 ⊢ □ GIVEN["x"] ▷ ¬ CLAIM ▷ LOG')["flow"][0]
check("¬ step: the one-line says/flow word keep the ban (checklist read 'then claim' for ¬ CLAIM; 11/19)",
      "then never claim, then log" in _ns["says"] and [s["word"] for s in _ns["steps"]] == ["given", "never claim", "log"], _ns["says"])
check("¬ step inside a ¬ rule warns (double negative)", any("double negative" in w for w in pql.compile_pql('R ⊢ ¬ (DO["a"] ▷ ¬ LOG)')["warnings"]))

import tempfile
with tempfile.TemporaryDirectory() as _td:
    with open(os.path.join(_td, "lib.pql"), "w", encoding="utf-8") as f:
        f.write('-- a lib\nTWO ≜ SUM ▷ CUT\nR9 ⊢ □ DO["a rule that must not come along"]\nSUM(@x.md)\n')
    with open(os.path.join(_td, "loop.pql"), "w", encoding="utf-8") as f:
        f.write('USE "loop.pql"\nUSE "lib.pql"\n')
    _u = pql.compile_pql('USE "lib.pql"  -- macros\nTWO(@a.md)', _td)
    _d = pql.compile_pql('TWO ≜ SUM ▷ CUT\nTWO(@a.md)')
    check("USE: brings in the macros, same prompt as writing them inline", _u["prompt"] == _d["prompt"], _u["prompt"])
    check("USE: rules and tasks in the used file stay out", "must not come along" not in _u["prompt"] and "x.md" not in _u["prompt"], _u["prompt"])
    check("USE: a file that USEs itself compiles once, no loop", pql.compile_pql('USE "loop.pql"\nTWO(@a.md)', _td)["prompt"] == _d["prompt"])
    _e = err('USE "nope_missing.pql"\nSUM(@a.md)')
    check("USE: a missing file is a clear error", _e is not None and "can't find 'nope_missing.pql'" in str(_e), _e)
_ov = os.path.join(ROOT, "examples", "rules.pql")
if os.path.exists(_ov):
    with open(_ov, encoding="utf-8") as f:
        _ovt = f.read()
    _r = pql.compile_pql(_ovt, os.path.dirname(_ov))
    check("USE: the example rules file compiles with its USE line, no warnings", "Standing rules" in _r["prompt"] and not _r["warnings"], _r["warnings"])

_h = lambda t: [w for w in pql.compile_pql(t)["warnings"] if "hides a ban" in w]
check("DO text starting with never/don't warns and suggests a ¬ step", _h('R ⊢ □ DO["never poll a test"] ▷ LOG') and "¬ DO[\"poll a test" in _h('R ⊢ □ DO["never poll a test"]')[0] and _h("R ⊢ □ DO[\"Don't guess\"]"))
_hp = _h('R ⊢ □ DO["text files: UTF-8; never save via Out-File"]')
check("ban after ';' in a packed DO warns: split into its own ¬ step", len(_hp) == 1 and "after its ';'" in _hp[0] and '¬ DO["save via Out-File' in _hp[0], _hp)
check("no ban hint for mid-sentence never, ¬ steps, ¬ rules or plain tasks", not (_h('R ⊢ □ DO["keep it, never poll"]') or _h('R ⊢ □ LOG ▷ ¬ DO["poll"]') or _h('R ⊢ ¬ DO["never x"]') or _h('DO["never x"]')))
_hm = _h('SHIP ≜ LOG ▷ DO["never push secrets"]\nR1 ⊢ □ SHIP\nR2 ⊢ "release" ⇒ □ SHIP')
_hv = _h('R ⊢ □ DO["list what goes in"] ▷ DO["never his chats, history"]') + _h('R ⊢ □ DO["keep it; never the old one"]')
check("verbless ban ('never his chats'): hint asks for the verb back, never offers a bare ¬ DO[\"his chats\"]; a real verb ('never argue') is unchanged",
      len(_hv) == 2 and all("no verb" in w and "<verb> " in w for w in _hv) and not any('¬ DO["his chats' in w for w in _hv)
      and "no verb" not in _h('R ⊢ □ DO["never argue a point"]')[0], _hv)
_hn = _h('R ⊢ □ DO["UTF-8; never PowerShell Set-Content"]') + _h('R ⊢ □ DO["never GitHub"]')
check("verbless ban starting with a name ('never PowerShell ...', 'never GitHub'): hint asks for the verb back; lowercase verbs stay plain",
      len(_hn) == 2 and all("no verb" in w and "<verb> " in w for w in _hn) and not any('¬ DO["PowerShell' in w for w in _hn)
      and "no verb" not in _h('R ⊢ □ DO["never poll a test"]')[0], _hn)
check("ban hint in a macro names the macro (where the text is), once for all rules using it", len(_hm) == 1 and _hm[0].startswith("macro SHIP (used by rule R1)"), _hm)

import re as _re
import tempfile as _tf0
_root =os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

import tempfile as _tf
check("CRLF line ends compile the same as LF (USE and ≜ lines)",
      pql.compile_pql('M ≜ LOG\r\nR ⊢ □ M\r\n')["prompt"] == pql.compile_pql('M ≜ LOG\nR ⊢ □ M\n')["prompt"])

_gov = [v["verb"] for v in json.load(open(os.path.join(ROOT, "pql", "stdlib.json"), encoding="utf-8"))["verbs"] if v["cat"] == "govern"]
with open(os.path.join(ROOT, "GRAMMAR.md"), encoding="utf-8") as f:
    _gl = _re.search(r"\*govern\*\s+verbs in `stdlib.json` \(([^)]*)\)", f.read())
_gm = [v.strip() for v in _gl.group(1).split(",")] if _gl else []
check("GRAMMAR.md's govern-verb list matches stdlib.json", _gm == _gov, f"doc {_gm} vs stdlib {_gov}")
_alt_pairs = [("SUM ▷ CUT", "SUM |> CUT"), ("SUM ▷ CUT", "SUM >> CUT"), ("SUM ∘ CUT", "SUM << CUT"),
              ("SUM → table", "SUM -> table"), ("∀ x ∈ @a.md : SUM(x)", "each x in @a.md : SUM(x)"),
              ("∃ x ∈ @a.md : CHK(x)", "any x in @a.md : CHK(x)"), ("SUM[len≤100w]", "SUM[len<=100w]"),
              ("SUM[sev≥high]", "SUM[sev>=high]"), ("SUM[x≠1]", "SUM[x!=1]"), ("SUM ‖ CUT", "SUM || CUT"),
              ("SUM ↻ 3", "SUM loop 3"), ('SUM ↻ "until done"', 'SUM loop "until done"'), ("M ≜ SUM\nM", "M ::= SUM\nM"),
              ("R ⊢ □ SUM", "R |- □ SUM"), ('R ⊢ "x" ⇒ □ SUM', 'R ⊢ "x" => □ SUM'), ("R ⊢ □ SUM", "R ⊢ always SUM"),
              ("R ⊢ ¬ SUM", "R ⊢ never SUM"), ("R ⊢ ¬ ( SUM ▷ CUT )", "R ⊢ never ( SUM ▷ CUT )"),
              ("R ⊢ □ SUM ▷ ¬ CUT", "R |- always SUM >> never CUT"), ('SUM("a")', "SUM('a')")]
_alt_bad = [b for a, b in _alt_pairs
            if pql.compile_pql(a)["prompt"] != pql.compile_pql(b)["prompt"]
            or pql.compile_pql(a).get("warnings") != pql.compile_pql(b).get("warnings")]
with open(os.path.join(ROOT, "GRAMMAR.md"), encoding="utf-8") as f:
    _gtext = f.read()
_alt_toks = []
for _row in _re.findall(r"^\| `[^\n]*$", _gtext, _re.M):
    _cells = _re.split(r"(?<!\\)\|", _row)
    if len(_cells) > 2:
        for _t in _re.findall(r"`([^`]+)`", _cells[2]):
            _t = _t.replace("\\|", "|")
            _alt_toks += [_t.split()[0]] if " in " in _t else (["'"] if "..." in _t else _t.split())
_alt_untested = [t for t in _alt_toks if not any(t in b for _, b in _alt_pairs)]
check("GRAMMAR.md symbol table: each ASCII/word spelling compiles like its symbol, and each has a test pair",
      not _alt_bad and not _alt_untested and len(_alt_toks) >= 15,
      f"differ: {_alt_bad}; no test pair: {_alt_untested}; found {len(_alt_toks)}")

_w = lambda s: pql.compile_pql(s)["warnings"]
check("misspelled modifier: [lenght=3] suggests len", any("did you mean len" in w for w in _w('FIND(@a.txt)[lenght=3]')), _w('FIND(@a.txt)[lenght=3]'))
check("misspelled bare modifier: [strcit] says it was read as focus, suggests strict", any("read as focus" in w and "strict" in w for w in _w('SUM(@a.txt)[strcit]')), _w('SUM(@a.txt)[strcit]'))
check("bare focus words and exact modifiers give no misspelling warning", not any("did you mean" in w for w in _w('SUM(@a.txt)[risks, strict, honest]')), _w('SUM(@a.txt)[risks, strict, honest]'))



import tempfile as _tf
with _tf.TemporaryDirectory() as _d:
    _pa, _pb = os.path.join(_d, "v1.pql"), os.path.join(_d, "v2.pql")
    open(_pa, "w", encoding="utf-8").write('-- v1\nRUN ≜ DO["take one step"]\nS1 ⊢ □ DO["know: the reset"]\nS2 ⊢ □ DO["old rule"]\n')
    open(_pb, "w", encoding="utf-8").write('-- v2 comment changed\nUSE "common.pql"\nRUN ≜ DO["take one step"]\nS1 ⊢ □ GIVEN["the reset"]\nS3 ⊢ □ DO["new rule"]\n')
    _df = pql.diff_versions(_pa, _pb)
_dl = _df.splitlines()
check("diff: counts added/removed/changed, ignores comments and unchanged lines", "2 added, 1 removed, 1 changed" in _dl[0] and not any("RUN" in l for l in _dl), _df)
check("diff: + USE and + S3, - S2, ~ S1 with only the changed span", '+ USE "common.pql"' in _dl and any(l.startswith("+ S3:") for l in _dl)
      and any(l.startswith("- S2:") for l in _dl) and any(l.startswith("~ S1:") and '[-DO["know: -]{+GIVEN["+}' in l for l in _dl), _df)

import subprocess as _sp
_pp = os.path.join(ROOT, "pql", "__init__.py")
_handled = set(_re.findall(r'"(--[a-z]+)" in args', open(_pp, encoding="utf-8").read()))
_h = _sp.run([sys.executable, "-m", "pql", "--help"], capture_output=True, text=True, encoding="utf-8")
check("cli --help: exit 0 and lists every flag __main__ handles", _h.returncode == 0 and _handled and all(f in _h.stdout and f in pql.CLI_FLAGS for f in _handled),
      f"rc={_h.returncode} missing={[f for f in _handled if f not in _h.stdout or f not in pql.CLI_FLAGS]}")
_u = _sp.run([sys.executable, "-m", "pql", "--explian", "x.pql"], capture_output=True, text=True, encoding="utf-8")
_live = os.path.join(ROOT, "examples", "rules.pql")
_ov = _live
_cf = lambda *a: _sp.run([sys.executable, "-m", "pql", *a], capture_output=True, text=True, encoding="utf-8")
_byfile, _bare1, _barefmt, _filefmt, _miss = _cf("--file", _ov), _cf(_ov), _cf(_ov, "--fmt"), _cf("--fmt", "--file", _ov), _cf("--file", "no_such_file.pql")
check("cli: a lone .pql path compiles that file like --file PATH (used to parse the path text: unexpected character '/')",
      _bare1.returncode == 0 and _byfile.returncode == 0 and _bare1.stdout == _byfile.stdout and _barefmt.stdout == _filefmt.stdout and _barefmt.stdout != _bare1.stdout,
      (_bare1.returncode, _bare1.stderr[:120]))
check("cli: --file with a missing path is a clean 'PQL file error', no traceback", _miss.returncode == 1 and "PQL file error" in _miss.stderr
      and "Traceback" not in _miss.stderr, _miss.stderr[-160:])
check("looks_like_file: a real .pql path or a path with a separator yes; PQL lines and missing files no",
      pql.looks_like_file(_ov) and not pql.looks_like_file("SUM(@a/b.md)") and not pql.looks_like_file("no_such.pql")
      and not pql.looks_like_file("REV(@x.md) ▷ FIX"), "")
_empty = [_sp.run([sys.executable, "-m", "pql", *a], capture_output=True, text=True, encoding="utf-8", input="") for a in ([], [""], ["--fmt"])]
_piped = _sp.run([sys.executable, "-m", "pql"], capture_output=True, text=True, encoding="utf-8", input="SUM(@a.md)")
check("cli: no PQL (bare run, \"\" or --fmt alone, empty stdin) exits 1 with the usage, not a parse error at col 1; piped PQL still compiles",
      all(r.returncode == 1 and "nothing to compile" in r.stderr and "--file PATH" in r.stderr and "line 1, col 1" not in r.stderr for r in _empty)
      and _piped.returncode == 0 and _piped.stdout.strip(), [(r.returncode, r.stderr[:60]) for r in _empty] + [(_piped.returncode, _piped.stderr[:60])])
check("cli: unknown flag exits 1 with the usage, not 'unknown verb'", _u.returncode == 1 and "unknown option --explian" in _u.stderr and "--explain" in _u.stderr, _u.stderr[:200])

_vbad = []
for _v in pql.LIB["verbs"]:
    _forms, _ps = [_v["verb"], _v["word"].replace(" ", "-")], []
    for _f in _forms:
        try:
            _r = pql.compile_pql(_f + "(@x.md)")
        except pql.PQLError as _e:
            _vbad.append(f"{_f}: {_e.msg}"); continue
        if _r["warnings"] or _v["does"].split("{")[0].strip()[:30] not in _r["prompt"]:
            _vbad.append(f"{_f}: {_r['warnings'] or 'does-text missing'}")
        _ps.append(_r["prompt"])
    if len(set(_ps)) > 1:
        _vbad.append(f"{_v['verb']}: word form gives a different prompt")
for _m in pql.LIB["macros"]:
    try:
        if pql.compile_pql(_m + "(@x.md)")["warnings"]:
            _vbad.append(f"{_m}: warnings")
    except pql.PQLError as _e:
        _vbad.append(f"{_m}: {_e.msg}")
check(f"all {len(pql.LIB['verbs'])} verbs (code + word) and {len(pql.LIB['macros'])} macros compile clean", not _vbad, _vbad[:5])
check("two-word verb word takes a hyphen: act-as = ROLE", pql.compile_pql('act-as("an editor")')["prompt"] == pql.compile_pql('ROLE("an editor")')["prompt"])
_ca = 'USE "a.pql"\nS1 ⊢ □ DO["x"]\nS2 ⊢ □ DO["y"]\nRUN ≜ DO["z"]'
_cb = 'USE "b.pql"\nS1 ⊢ □ DO["x2"]\nS3 ⊢ □ DO["w"]\nRUN ≜ DO["z"]'
check("change_summary: +added, -removed, ~changed, USE lines short", pql.change_summary(_ca, _cb) == "+USE, +S3, -USE, -S2, ~S1",
      pql.change_summary(_ca, _cb))
check("change_summary: no rule change -> (none)", pql.change_summary(_ca, _ca + "\n-- a comment") == "(none)")

import tempfile as _tf, json as _js

_d = pql.LIB["by_name"]["DO"]["does"]
_two = pql.compile_pql('R1 ⊢ □ DO["a"] ▷ DO["b"]\nR2 ⊢ □ DO["c"]\nR3 ⊢ □ ¬ DO["d"] ▷ STATUS')["prompt"]
check("rules: a verb's meaning appears once across all rules, with the note saying so; every step's own text stays",
      _two.count(_d) == 1 and "first use" in _two and all(f"{x}" in _two for x in "abcd"), _two)
_one = pql.compile_pql('R1 ⊢ □ DO["a"]')["prompt"]
check("rules: no repeats means no 'first use' note", _d in _one and "first use" not in _one, _one)
_neg = pql.compile_pql('R1 ⊢ □ STATUS ▷ ¬ DO["x"]\nR2 ⊢ □ DO["y"]')["prompt"]
check("rules: a ¬ DO step (which never prints DO's meaning) doesn't use up its first spelling", _d in _neg, _neg)
_task = pql.compile_pql('DO["a"] ▷ DO["b"]')["prompt"]
check("tasks still spell each step's meaning out (they stand alone)", _task.count(pql.LIB["by_name"]["DO"]["does"]) == 2, _task)

import hashlib as _hl
_bad, _jobs = [], {}
_bad += [f"job {n} logged under {' and '.join(v)}" for n, v in sorted(_jobs.items()) if len(v) > 1]

_names = [v["verb"] for v in pql.LIB["verbs"]] + [v["word"].replace(" ", "-") for v in pql.LIB["verbs"]] \
    + list(pql.LIB["macros"]) + list(pql.LIB["mods"]) + list(pql.LIB["outputs"]) + [s["sym"] for s in pql.LIB["syntax"]] \
    + list(pql.LIB["units"]) + list(pql.LIB["categories"])
_bad = []
for _n in _names:
    try:
        _x = pql.explain(_n)
        if "doesn't compile" in _x:
            _bad.append(f"{_n}: example doesn't compile")
    except KeyError as _e:
        _bad.append(f"{_n}: {_e}")
check(f"--explain covers all {len(_names)} library names, each example compiles", not _bad, "; ".join(_bad[:5]))
check("--explain finds a verb by its word and a symbol by its ascii form",
      pql.explain("act-as").startswith("ROLE (") and pql.explain("|>").startswith("▷:"))
try:
    pql.explain("SETTEL")
    _e = ""
except KeyError as _k:
    _e = _k.args[0]
check("--explain on a typo suggests the verb", "did you mean SETTLE" in _e, _e)
_u, _c = pql.explain("1h"), pql.explain("govern")
check("--explain a unit ('1h': hour, the example compiles with it) and a category ('govern' lists AREA)",
      _u.startswith("h: unit, hours") and "1 hour" in _u and "AREA" in _c.split("verbs:")[1], _u + " || " + _c)
_tmp = os.path.join(tempfile.mkdtemp(), "x.pql")
with open(_tmp, "w", encoding="utf-8") as _f:
    _f.write('PREP ≜ READ ▷ SUM\nR1 ⊢ "a new file" ⇒ □ PREP\n')
_m, _r, _st = pql.explain("PREP", [_tmp]), pql.explain("R1", [_tmp]), pql.explain("START", [os.path.join(ROOT, "examples", "common.pql")])
check("--explain a file macro (where, source line, its steps compiled) and a rule id; START found in the example file",
      _m.startswith("PREP: macro defined in") and "line 1" in _m and "(READ)" in _m and "(SUM)" in _m
      and _r.startswith("R1: rule defined in") and "when a new file" in _r
      and "examples/common.pql" in _st and "(LIVE)" in _st, _m + " || " + _r)
_b5 = pql.explain("K5", [os.path.join(ROOT, "examples", "common.pql"), os.path.join(ROOT, "examples", "rules.pql")])
check("--explain an id two files define names the other file", "also defined in: examples/rules.pql" in _b5, _b5[:300])

_s = pql.suggest('A ⊢ □ DO["fix the typo"] ▷ DO["do it"]\nB ⊢ □ DO["root cause it first"] ▷ DO["think hard"]')
check("--suggest finds FIX and ROOT (two words), skips 'do it' and non-verbs, gives lines",
      [(h["verb"], h["line"]) for h in _s] == [("FIX", 1), (pql.LIB["by_name"]["ROOT-CAUSE"]["verb"], 2)], str(_s))
_k = 'A ⊢ □ DO["name its cause"] -- keep DO\nB ⊢ □ DO["fix it"] ▷ DO["name it"] -- keep DO NAME\nC ⊢ □ DO["fix it"] -- keep DO CHK\nD ⊢ □ DO["name it"]'
check("--diff/change list ignore a trailing comment, but not '--' inside quotes",
      pql.change_keys('A ⊢ □ DO["x"]', 'A ⊢ □ DO["x"]  -- keep DO') == ([], [], [])
      and pql.change_keys('A ⊢ □ DO["x"]', 'A ⊢ □ DO["x -- y"]')[2] == ["A"])
check("--suggest skips lines marked '-- keep DO' (all, or just the named verbs); others still listed",
      [(h["verb"], h["line"]) for h in pql.suggest(_k)] == [("FIX", 2), ("FIX", 3), ("NAME", 4)], str(pql.suggest(_k)))
_pf = pql.suggest('A ⊢ ¬ DO["settle on copying it"]\nB ⊢ □ DO["read it to Sam first"]\nC ⊢ □ DO["read this to me"]\n'
                  'D ⊢ □ DO["read it to the end"]\nE ⊢ □ DO["check out the repo"]\nF ⊢ □ DO["settle the jobs"]\nG ⊢ □ DO["root cause it"]')
check("--suggest skips phrasal senses (settle on, check out) and a listener (read it to Sam/me); real senses stay",
      [h["line"] for h in _pf] == [4, 6, 7], str(_pf))
_os = pql.suggest('A ⊢ □ DO["name its kind first"]\nB ⊢ □ DO["name each step\'s check"]\nC ⊢ □ DO["name what broke"]\nD ⊢ □ DO["name the new module"]')
check("--suggest: a verb's stdlib other_sense patterns skip its other meaning (NAME: 'name its/each/what' = identify); coin sense stays",
      [h["line"] for h in _os] == [4], str(_os))
_os2 = pql.suggest('A ⊢ □ DO["decide by what measurably works best"]\nB ⊢ □ DO["decide which one ships"]\nC ⊢ □ DO["decide whether to ship it"]\n'
                   'D ⊢ □ DO["solve them in parallel"]\nE ⊢ □ DO["solve both together"]\nF ⊢ □ DO["solve x^2 = 4"]')
check("--suggest: DEC (yes/no) skips 'decide by/which/how' and SOLVE (math) skips 'solve them in parallel/together'; real senses stay",
      [(h["line"], h["verb"]) for h in _os2] == [(3, "DEC"), (6, "SOLVE")], str(_os2))
_oc = pql.suggest('A ⊢ □ DO["claim the inbox; answer on the claude card"]\nB ⊢ □ DO["claim credit for the fix"]\nC ⊢ □ DO["claim that it works"]\n'
                  'D ⊢ □ DO["claim the files first"]\nE ⊢ □ DO["claim pql/pql.py before editing"]\nF ⊢ □ DO["claim them on the board"]\nG ⊢ □ DO["claim notes.md"]')
check("--suggest: CLAIM skips non-file objects (the inbox, credit, that ...); file, path and pronoun objects stay",
      [(h["line"], h["verb"]) for h in _oc] == [(4, "CLAIM"), (5, "CLAIM"), (6, "CLAIM"), (7, "CLAIM")], str(_oc))
_ocl = pql.suggest('A ⊢ □ DO["classify: shared cause φ and class C before acting"]\nB ⊢ □ DO["classify the root cause"]\nC ⊢ □ DO["classify φ first"]\n'
                   'D ⊢ □ DO["classify each ticket by team"]\nE ⊢ □ DO["classify the causes of delay into three buckets"]\nF ⊢ □ DO["classify the logs"]')
check("--suggest: CLS skips 'classify (the shared/root) cause / φ' (= name the root cause); sorting items stays",
      [(h["line"], h["verb"]) for h in _ocl] == [(4, "CLS"), (5, "CLS"), (6, "CLS")], str(_ocl))
_otg = pql.suggest('A ⊢ □ DO["tag [AI] next to every you/I meaning the AI"]\nB ⊢ □ DO["tag WIP next to each draft"]\nC ⊢ □ DO["tag each line with \'[old]\'"]\n'
                   'D ⊢ □ DO["tag each ticket"]\nE ⊢ □ DO["tag the posts with short topic labels"]')
check("--suggest: TAG skips a fixed marker ('tag [X]', 'tag X next to ...', 'with \\'[old]\\''); topic labelling stays",
      [(h["line"], h["verb"]) for h in _otg] == [(4, "TAG"), (5, "TAG")], str(_otg))
_odc = pql.suggest('A ⊢ □ DO["check which the evidence supports; document it"]\nB ⊢ □ DO["document the finding and why"]\nC ⊢ □ DO["document each decision in design_notes.md"]\n'
                   'D ⊢ □ DO["document the API"]\nE ⊢ □ DO["document the new endpoint with examples"]')
check("--suggest: DOC skips recording a result ('; document it', 'document the finding/decision'); usage docs stay",
      [(h["line"], h["verb"]) for h in _odc if h["verb"] == "DOC"] == [(4, "DOC"), (5, "DOC")], str(_odc))
_ord = pql.suggest('A ⊢ □ DO["check the structure map first; keep it current"]\nB ⊢ □ DO["check notes.md before editing"]\nC ⊢ □ DO["check the inbox"]\n'
                   'D ⊢ □ DO["check direction before authenticity"]\nE ⊢ □ DO["check that the map matches the disk"]\nF ⊢ □ DO["check the log for errors"]')
check("--suggest: 'check the <map/doc/notes/inbox/x.md> (first|before)' = READ (consult it); verifying a condition stays CHK",
      [(h["line"], h["verb"]) for h in _ord if not h.get("part")] == [(1, "READ"), (2, "READ"), (3, "READ"), (4, "CHK"), (5, "CHK")], str(_ord))
_os4 = pql.suggest('A ⊢ □ DO["plan for Windows and Linux"]\nB ⊢ □ DO["plan for failure"]\nC ⊢ □ DO["plan the migration"]')
check("--suggest: PLAN (write a plan) skips 'plan for Windows/both/failure/when ...' (= support or allow for it); 'plan the migration' stays",
      [(h["line"], h["verb"]) for h in _os4] == [(3, "PLAN")], str(_os4))
_os3 = pql.suggest('A ⊢ □ DO["check how nature solves the analog"]\nB ⊢ □ DO["check what changed upstream"]\nC ⊢ □ DO["check the tests pass"]')
check("--suggest: CHK (pass/fail) skips 'check how/what/where ...' (= look into it); 'check the tests pass' stays",
      [(h["line"], h["verb"]) for h in _os3] == [(3, "CHK")], str(_os3))
_os5 = pql.suggest('A ⊢ □ DO["check the last real transcript for work that never reached the docs"]\nB ⊢ □ DO["check the logs for errors"]\n'
                   'C ⊢ □ DO["check the build passes for Windows"]\nD ⊢ □ DO["check the tests pass"]')
check("--suggest: CHK (pass/fail) skips 'check X for work/errors/gaps ...' (= search it); 'check the build passes for Windows' stays",
      [(h["line"], h["verb"]) for h in _os5] == [(3, "CHK"), (4, "CHK")], str(_os5))
_os6 = pql.suggest('A ⊢ □ DO["add it to rules.md, memory and this file"]\nB ⊢ □ DO["add it to a.md and b.md"]\n'
                   'C ⊢ □ DO["add the line to notes.md and say the path"]\nD ⊢ □ DO["add the result to notes.md"]\n'
                   'E ⊢ □ DO["write file out.md, log.md"]\nF ⊢ □ DO["write file out.md"]')
check("--suggest: one-file verbs (APPEND, WRITE: 'one file ... change no other file') skip a DO that names several files; one file stays",
      [(h["line"], h["verb"]) for h in _os6] == [(3, "APPEND"), (4, "APPEND"), (6, "WRITE")], str(_os6))
_ss = pql.suggest('A ⊢ □ DO["keep NOTES.md and the chart current"]\nB ⊢ □ DO["track doc size vs code size"]\nC ⊢ □ DO["keep the old one in archive/"]')
check("--suggest: a verb's stdlib same_sense patterns find phrasings that don't open with its word (keep X current, track -> UPKEEP)",
      [(h["line"], h["verb"]) for h in _ss] == [(1, "UPKEEP"), (2, "UPKEEP")], str(_ss))
_us = pql.suggest('A ⊢ □ DO["update that step\'s status"]\nB ⊢ □ DO["update the statuses in mission.json"]\nC ⊢ □ DO["update the code to use the new API"]')
check("--suggest: 'update ... status(es)' -> UPKEEP; 'update the code' (an edit, not upkeep) stays DO",
      [(h["line"], h["verb"]) for h in _us] == [(1, "UPKEEP"), (2, "UPKEEP")], str(_us))
_pk = pql.suggest('A ⊢ □ DO["for each cause: what must be true; check the evidence"]\nB ⊢ □ DO["fix the root; then rest"]\n'
                  'C ⊢ □ DO["x; settle on it"]\nD ⊢ □ DO["y; check the evidence"] -- keep DO CHK\n'
                  'E ⊢ □ DO["S = a; WORKAROUND = b; name and logos reserved; questions go to the model"]')
check("--suggest: a verb after ';' in a packed DO is offered with its part (first part unchanged, phrasal/keep rules apply to parts)",
      [(h["line"], h["verb"], h.get("part")) for h in _pk] == [(1, "CHK", "check the evidence"), (2, "ROOTFIX", None)], str(_pk))
_rf = pql.suggest('A ⊢ □ DO["classify before fixing: name φ and its class C"]\nB ⊢ □ DO["classify the failure first"]\nC ⊢ □ DO["classify each ticket by team"]')
check("--suggest: root-cause 'classify before fixing' / 'classify the failure' -> ROOTFIX, sorting items stays CLS",
      [(h["line"], h["verb"]) for h in _rf] == [(1, "ROOTFIX"), (2, "ROOTFIX"), (3, "CLS")], str(_rf))
_rr = pql.suggest('A ⊢ □ DO["fix the root; if the thing itself is wrong, build the right thing"]\nB ⊢ □ DO["fix the root cause first"]\n'
                  'C ⊢ □ DO["fix its roots"]\nD ⊢ □ DO["fix the typo in the root README"]\nE ⊢ □ DO["fix the map, not the disk"]')
check("--suggest: 'fix the root (cause)' -> ROOTFIX, not FIX (fix errors, change nothing else); other fixes stay FIX",
      [(h["line"], h["verb"]) for h in _rr] == [(1, "ROOTFIX"), (2, "ROOTFIX"), (3, "ROOTFIX"), (4, "FIX"), (5, "FIX")], str(_rr))
check("stdlib same_sense entries are lists of valid regexes",
      all(isinstance(v.get("same_sense", []), list) and all(re.compile(p) for p in v.get("same_sense", [])) for v in pql.LIB["verbs"]))
_gv = lambda t: [(h["verb"], h.get("part")) for h in pql.suggest('A ⊢ □ DO["' + t + '"]')]
check("--suggest offers GIVEN for a DO that states a fact (subject + is/are), not for an order, a condition or a passive duty",
      _gv("shared code, app code, rule docs are locked") == [("GIVEN", None)]
      and _gv("stay in SANDBOX; the rest is finished work") == [("GIVEN", "the rest is finished work")]
      and _gv("make sure the build is green") == [] and _gv("if a tool's functions are good, study them") == []
      and _gv("session_summary.md is rewritten at every session end") == [] and _gv("the goal is to ship") == [],
      str([_gv(t) for t in ("shared code, app code, rule docs are locked", "make sure the build is green", "the goal is to ship")]))
check("stdlib other_sense entries are lists of valid regexes",
      all(isinstance(v.get("other_sense", []), list) and all(re.compile(p) for p in v.get("other_sense", [])) for v in pql.LIB["verbs"]))

_v = pql.verb_share('CHK ≜ DO["a"] ▷ FIX\nFIX ⊢ □ DO["x"] ▷ CHK["y"] ▷ SETTLE')
check("verb_share counts DO vs typed verbs, skips a macro name / rule id spelled like a verb",
      _v == {"typed": 3, "do": 2, "do_share": 0.4}, str(_v))

_cs = pql.compile_pql('A ⊢ □ DO["fix the typo"] ▷ CHK["x"]\nDO["do it"]')
check("compile_pql returns suggest hints (same as suggest())",
      [(h["verb"], h["line"]) for h in _cs["suggest"]] == [("FIX", 1)] and pql.compile_pql('CHK["x"]')["suggest"] == [], str(_cs.get("suggest")))

_u1 = pql.compile_pql('DO["x", budget≤1h]'); _u2 = pql.compile_pql('DO["x", budget≤30m, len≤5d]')
check("time units h/m compile (1 hour singular, 30 minutes) and an unknown unit letter warns",
      "budget: 1 hour." in _u1["prompt"] and not _u1["warnings"] and "30 minutes" in _u2["prompt"]
      and any("unit 'd'" in w for w in _u2["warnings"]), str((_u1, _u2))[:300])

_a1 = pql.compile_pql('SUM[len≤1l, at="the last line, on its own"]')
check("at= modifier places the result in the reply (no misspelled-modifier warning)",
      "Put it here in your reply: the last line, on its own." in _a1["prompt"] and not _a1["warnings"], str(_a1)[:300])

_r1 = pql.compile_pql('CHUNK ≜ RAMP[focus="inputs of 1-10 MB first"]\nCHUNK')
_r2 = [h["verb"] for h in pql.suggest('X ≜ DO["small inputs first, one at a time"] ▷ DO["start small"] ▷ DO["ramp up hiring next year"]')]
check("RAMP: smallest input first, bigger only after a pass; suggest finds 'small inputs first' / 'start small', not 'ramp up hiring'",
      "smallest input" in _r1["prompt"] and "only after the smaller one passes" in _r1["prompt"] and "1-10 MB" in _r1["prompt"]
      and not _r1["warnings"] and _r2 == ["RAMP", "RAMP"], str((_r1, _r2))[:300])

_k1 = pql.compile_pql('S1 ⊢ □ CHECKPOINT[budget≤1h]')
_k2 = [h["verb"] for h in pql.suggest('X ≜ DO["save partial results as you go"] ▷ DO["keep interim results in a file"] ▷ DO["checkpoint files are 2 GB"]')]
check("CHECKPOINT: partial results saved as you go, next run resumes; suggest finds 'save partial results', not 'checkpoint files'",
      "as you go" in _k1["prompt"] and "picks up where it stopped" in _k1["prompt"] and "1 hour" in _k1["prompt"]
      and not _k1["warnings"] and _k2 == ["CHECKPOINT", "CHECKPOINT", "GIVEN"], str((_k1, _k2))[:300])

_u1 = pql.compile_pql('B3 ⊢ "a text file is read or written" ⇒ □ UTF8')
_u2 = [h["verb"] for h in pql.suggest('X ≜ DO["text files: UTF-8"] ▷ DO["utf-8 everywhere"] ▷ DO["decode the UTF-8 bytes"]')]
check("UTF8: UTF-8, no Set-Content/Out-File saves, symbols + parse checked; suggest finds 'text files: UTF-8', 'decode the UTF-8 bytes' stays DECD",
      "UTF-8" in _u1["prompt"] and "Out-File" in _u1["prompt"] and "still parses" in _u1["prompt"]
      and not _u1["warnings"] and _u2 == ["UTF8", "UTF8", "DECD"], str((_u1, _u2))[:300])

_a1 = pql.compile_pql('B1 ⊢ □ AREA["SANDBOX"]')
_a2 = [h["verb"] for h in pql.suggest('X ≜ DO["stay in your area: SANDBOX only"] ▷ DO["only touch SANDBOX files"] ▷ DO["area of a circle"]')]
check("AREA: only inside the area, outside is finished work, ask first; suggest finds 'stay in your area', 'only touch', not 'area of a circle'",
      "Work only inside this area" in _a1["prompt"] and "finished work" in _a1["prompt"] and "SANDBOX" in _a1["prompt"]
      and not _a1["warnings"] and _a2 == ["AREA", "AREA"], str((_a1, _a2))[:300])

_n1 = pql.compile_pql('RUN ≜ NEXT["SANDBOX/web_game/mission.json", focus="roadmap[0]"]\nRUN')
_n2 = [h["verb"] for h in pql.suggest('X ≜ DO["take the next roadmap step in mission.json"] ▷ DO["do the next item in plan.md"] ▷ DO["next to the door"]')]
check("NEXT: first open plan item, one only, first concrete option; suggest finds 'take the next roadmap step', 'do the next item', not 'next to'",
      "first item that is not done" in _n1["prompt"] and "first concrete one" in _n1["prompt"] and "smallest step toward that goal" in _n1["prompt"] and "mission.json" in _n1["prompt"]
      and not _n1["warnings"] and _n2 == ["NEXT", "NEXT"], str((_n1, _n2))[:300])

_r1 = pql.compile_pql('B9 ⊢ "a failure" ⇒ □ ROOTFIX')
_r2 = [h["verb"] for h in pql.suggest('X ≜ DO["fix the cause, not the case"] ▷ DO["name its cause and what else it hits"] ▷ DO["fix the class name typo"]')]
check("ROOTFIX: cause + reach, whole class, one-off said, untested members, fix level; suggest finds 'fix the cause', 'fix the class name typo' stays FIX",
      "what else that cause hits" in _r1["prompt"] and "whole class" in _r1["prompt"] and "nobody has tested" in _r1["prompt"] and "fix level" in _r1["prompt"]
      and not _r1["warnings"] and _r2 == ["ROOTFIX", "ROOTFIX", "FIX"], str((_r1, _r2))[:300])

_m1 = pql.compile_pql('B8 ⊢ □ METHOD')
_m2 = [h["verb"] for h in pql.suggest('X ≜ DO["name each step\'s reasoning kind and run its check"] ▷ DO["stuck: fixedness counters, keep searching"] ▷ DO["name the file"]')]
check("METHOD: reasoning kind + check, run checkable things, fixedness counters, short chains, confidence; suggest finds 'name each step's reasoning kind', 'stuck: fixedness counters'",
      "kind of reasoning" in _m1["prompt"] and "fixedness counters" in _m1["prompt"] and "short" in _m1["prompt"] and "confidence" in _m1["prompt"]
      and not _m1["warnings"] and _m2[:2] == ["METHOD", "METHOD"] and "METHOD" not in _m2[2:], str((_m1, _m2))[:300])

_cl = [pql.compile_pql(t)["warnings"] for t in ('R ⊢ □ CLAIM ▷ LOG ▷ ¬ CLAIM', 'M ≜ DO["poll it"]\nR ⊢ □ M ▷ ¬ DO["Poll  it"]',
                                               'R ⊢ □ READ[focus="a"] ▷ ¬ READ[focus="b"]', 'R ⊢ □ DO["a"] ▷ ¬ DO["b"]')]
check("□ X ... ¬ X in one rule warns 'says both' (through macros, case/space-blind); different text or focus= is fine",
      "says both CLAIM and never CLAIM" in " ".join(_cl[0]) and 'says both DO["poll it"]' in " ".join(_cl[1]) and not _cl[2] and not _cl[3], str(_cl))

_gt = 'NEXT ≜ DO["x"]\nR ⊢ □ READ["a.md"] ▷ GIVEN["b"] ▷ DO["c"] ▷ READ["d"]'
_g1 = pql.gloss(_gt)
_g2 = pql.gloss_check(_g1 + "\n" + _gt)
_g3 = pql.gloss_check(_g1.replace(pql.LIB["by_name"]["GIVEN"]["does"], "old text") + "\n-- VERB SUM: x\n" + _gt)
_gd = os.path.join(ROOT, "examples")
_gnew = "rules.pql"
with open(os.path.join(_gd, _gnew), encoding="utf-8") as _f:
    _gv = pql.gloss_check(_f.read())
check(f"--gloss: one '-- VERB X:' line per library verb used (DO, macro names skipped); check finds missing/stale/unused; example file ({_gnew}) fully glossed",
      [l.split(":")[0] for l in _g1.splitlines()] == ["-- VERB READ", "-- VERB GIVEN"] and _g2 == ([], [], [])
      and _g3 == ([], ["GIVEN"], ["SUM"]) and pql.gloss_check(_gt)[0] == ["READ", "GIVEN"] and _gv == ([], [], []), str((_g1, _g2, _g3, _gv))[:300])

_cr = "## R\n\n1. **One.** stop and say why\n2. **Two.** keep UTF-8\n"
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

import tempfile as _tf
_cd = _tf.mkdtemp()

import tempfile
_vt = tempfile.mkdtemp()
os.makedirs(_vt, exist_ok=True)
_rp, _cp = os.path.join(_vt, "rules.md"), os.path.join(_vt, "cl.json")
with open(_rp, "w", encoding="utf-8") as _f:
    _f.write(_cr)

import glob as _gl
_srcs = []
for _p in sorted(_gl.glob(os.path.join(ROOT, "examples", "*.pql"))):
    _srcs.append((os.path.basename(_p), open(_p, encoding="utf-8").read(), os.path.dirname(_p)))
_L = pql.LIB
_srcs += [("syntax " + s["id"], s["ex"], None) for s in _L["syntax"] if s.get("ex")]
_srcs += [("macro " + k, k + "(" + ",".join('"a"' for _ in m.get("params", [])) + ")" if m.get("params") else k, None) for k, m in _L["macros"].items()]
_srcs += [("verb " + v["verb"], v["verb"] + '(@notes.md)["focus"] → list', None) for v in _L["verbs"]]
_srcs += [("word " + v["word"], v["word"] + "(@notes.md)", None) for v in _L["verbs"]]
_srcs += [("mod " + k, "SUM(@a)[" + k + "≤3l]", None) for k in _L["mods"]] + [("mod= " + k, 'SUM(@a)[' + k + '="x y"]', None) for k in _L["mods"]]
_srcs += [("out " + k, "SUM(@a) → " + k, None) for k in _L["outputs"]]
_srcs += [("edge", 'R1 ⊢ "x \\"q\\" y" ⇒ □ DO["a"]', None), ("edge", 'DO["a\\\\b"]', None), ("edge", "SUM ▷ (REV ▷ SIMP) ↻ 3", None),
          ("edge", "CHK ? SUM : REV", None), ("edge", "SUM ∘ REV(@a)", None), ("edge", "R ⊢ ¬ SUM ▷ REV", None), ("edge", 'SUM(@"my file.md")', None)]
_bad, _n = [], 0
for _nm, _s, _b in _srcs:
    try:
        _r1 = pql.compile_pql(_s, _b)
    except pql.PQLError:
        continue
    _n += 1
    try:
        _r2 = pql.compile_pql(_r1["canonical"], _b)
        if _r2["prompt"] != _r1["prompt"] or _r2["canonical"] != _r1["canonical"]:
            _bad.append(_nm)
    except pql.PQLError as _e:
        _bad.append(f"{_nm}: {_e}")
check(f"canonical (--fmt) round-trips: same prompt + fixed point on the example files and all library examples ({_n})",
      not _bad and _n > 400, str(_bad[:5]))
_m = pql.compile_pql("SUM(@a) ▷ REV ▷ SIMP")
check("canonical round-trip check catches a lossy canonical", pql.compile_pql(_m["canonical"].replace(" ▷ REV", ""))["prompt"] != _m["prompt"])

def _free_ok():
    w = pql.compile_pql('WATCH["the running test"]')["prompt"]
    n = pql.compile_pql('SUM ▷ ¬ WATCH["the running test"]')["prompt"]
    d = pql.compile_pql('DO["fix the typo"]')["prompt"]
    f = pql.compile_pql('SUM[focus="speed"]')["prompt"]
    return ("failed. Specifically: the running test." in w and "failed. Specifically: the running test." in n
            and "Specifically" not in d and "Fix the typo." in d and "Specifically" not in f)
check("free text on a non-DO verb (plain and ¬) reads 'Specifically: ...'; DO's own text and named mods stay unlabelled", _free_ok())
_fl = pql.FREE_LABEL; pql.FREE_LABEL = ""
check("free-text label check catches the dangling fragment (label removed)", not _free_ok())
pql.FREE_LABEL = _fl

def _do_case_ok():
    a = pql.compile_pql('READ["x.md"] ▷ DO["run its START"]')["prompt"]
    b = pql.compile_pql('DO["pql.py --check first"] ▷ DO["node --check app.js"] ▷ DO["C:\\\\x is the root"]')["prompt"]
    c = pql.compile_pql('¬ DO["poll a running test"]')["prompt"]
    return ("nothing more. Run its START." in a and "pql.py --check first." in b
            and "node --check app.js." in b and "C:\\x is the root" in b and "Poll a running test" in c
            and not re.search(r"nothing more\. [a-z]", pql.compile_pql(open(_ov, encoding="utf-8").read(), os.path.dirname(_ov))["prompt"]))
check("DO's free text starts with a capital after DO's meaning; code/path first words stay as written; the example file has no lowercase start", _do_case_ok())

def _do_case_all_ok():
    d = pql.compile_pql('DO["classify: cause first"] ▷ DO["cross-check the rules"] ▷ DO["second-order: what breaks"] ▷ DO["revive_session(); read x"]')["prompt"]
    if not ("Classify: cause first." in d and "Cross-check the rules." in d and "Second-order: what breaks." in d
            and "revive_session(); read x." in d):
        return False
    for path in (_ov, os.path.join(ROOT, "examples", "common.pql")):
        p = pql.compile_pql(open(path, encoding="utf-8").read(), os.path.dirname(path))["prompt"]
        for m in re.finditer(r"(?:\(DO\): |nothing more\. )([a-z]\S*)", p):
            w = m.group(1).rstrip(":,;.")
            if not (re.search(r"[./\\_:(0-9]", w) or w.startswith("-")):
                return False
    return True
check("every DO step starts with a capital (label 'x:' and hyphenated first words too) in a test chain and the example files", _do_case_all_ok())
_sc = pql._sentence; pql._sentence = lambda t: t
check("DO sentence-case check catches the lowercase fragment (_sentence removed)", not _do_case_ok())
pql._sentence = _sc

def _ban_rule_ok():
    a = pql.compile_pql('X2 ⊢ ¬ DO["guess"]')["prompt"]
    b = pql.compile_pql('X3 ⊢ ¬ SUM')["prompt"]
    if not ("1. Never (¬ DO): Guess." in a and "1. Never (¬ SUM): Summarize" in b and "(DO): [on" not in a):
        return False
    for path in (_ov, os.path.join(ROOT, "examples", "common.pql")):
        if re.search(r"never do any of these:\n\s+1\. (?!Never \(¬ )", pql.compile_pql(open(path, encoding="utf-8").read(), os.path.dirname(path))["prompt"]):
            return False
    return True
check("a ¬ rule's steps print 'Never (¬ VERB): ...' (no 'Do (DO)' under 'never'), in a test rule and the example files", _ban_rule_ok())
_st = pql._step_text; pql._step_text = lambda *a, **k: _st(*a[:6], **{x: y for x, y in k.items() if x != "ban"})
check("ban-rule check catches the 'Do (DO)' label (ban flag dropped)", not _ban_rule_ok())
pql._step_text = _st


import freeze
import bench
_fz = __import__("json").load(open(freeze.FROZEN, encoding="utf-8"))
check("v1.0 freeze: grammar block, syntax table and every v1.0 verb code/word unchanged (pql/freeze.py)", not freeze.check(_fz), "; ".join(freeze.check(_fz)))
_now = freeze.snapshot()
_g = open(os.path.join(ROOT, "GRAMMAR.md"), encoding="utf-8").read()
_bad = [freeze.check(_fz, dict(_now, verbs={k: v for k, v in _now["verbs"].items() if k != "SUM"})),
        freeze.check(_fz, dict(_now, verbs=dict(_now["verbs"], REV="look over"))),
        freeze.check(_fz, freeze.snapshot(_g.replace("statement  :=", "statement :=", 1))),
        freeze.check(_fz, dict(_now, syntax_sha="0")), freeze.check(_fz, dict(_now, version="2.0"))]
check("freeze check catches a removed verb, a renamed word, a grammar edit, a syntax edit and a 2.x version", all(_bad), str([len(b) for b in _bad]))
_cov = bench.coverage()
check("every stdlib verb has at least one bench test (python pql/bench.py coverage)", not _cov["missing"], ", ".join(_cov["missing"]))
check("coverage check catches a verb with no test (stdlib_verbs suite left out)",
      bench.coverage([s for s in bench.list_suites() if s["name"] != "stdlib_verbs"])["missing"])


fails =[r for r in results if not r[1]]
for n, ok, d in results:
    print(("PASS " if ok else "FAIL ") + n + (f"  [{d}]" if d and not ok else ""))
print(f"{len(results) - len(fails)}/{len(results)} passed")
sys.exit(1 if fails else 0)
