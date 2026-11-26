import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUITES = os.path.join(HERE, "tests")
sys.path.insert(0, HERE)
import pql

CHECKS = {
    "compiles": "it compiles with no error",
    "error": "it must fail to compile (value: text the error must contain, optional)",
    "has": "the prompt contains the value",
    "lacks": "the prompt does not contain the value",
    "same": "it compiles to exactly the same prompt as the PQL in value",
    "tidy": "its tidy (canonical) form is exactly the value",
    "steps": "its verb chain is the value, e.g. SUM ▷ SIMP (statements split by ;)",
    "tokens≤": "the prompt is at most value tokens (estimate)",
    "warns": "it gives a warning (value: text the warning must contain, optional)",
    "prompt": "the prompt is exactly the value (a locked-in snapshot: any change to the prompt fails it)",
}
SAYS = {
    "compiles": ("Expect it to compile", None),
    "error": ("Expect a PQL error{v: containing “{v}”}", "text the error must contain (optional)"),
    "has": ("Expect the prompt to contain “{v}”", "text the prompt must contain"),
    "lacks": ("Expect the prompt NOT to contain “{v}”", "text the prompt must not contain"),
    "same": ("Expect the same prompt as {v}", "another PQL line"),
    "tidy": ("Expect the tidy form {v}", "the tidy (canonical) form"),
    "steps": ("Expect the steps {v}", "e.g. SUM ▷ SIMP"),
    "tokens≤": ("Expect at most {v} tokens of prompt", "a number of tokens"),
    "warns": ("Expect a warning{v: containing “{v}”}", "text the warning must contain (optional)"),
    "prompt": ("Expect exactly the locked-in prompt", "the exact prompt (use 📌 Lock in)"),
}


def _compile(text):
    try:
        return pql.compile_pql(text), None
    except pql.PQLError as e:
        return None, str(e)


def run_test(t):
    check, value = (t.get("check") or "compiles").strip(), str(t.get("value") or "")
    r, bad = _compile(t.get("pql") or "")
    try:
        if check == "error":
            ok = bad is not None and value in bad
            return {"pass": ok, "got": bad or "it compiled"}
        if check not in CHECKS:
            return {"pass": False, "got": f"unknown check {check!r}; the checks are: {', '.join(CHECKS)}"}
        if bad is not None:
            return {"pass": False, "got": bad}
        if check == "compiles":
            return {"pass": True, "got": "compiled"}
        if check == "has":
            return {"pass": value in r["prompt"], "got": r["prompt"]}
        if check == "lacks":
            return {"pass": value not in r["prompt"], "got": r["prompt"]}
        if check == "same":
            r2, bad2 = _compile(value)
            if bad2:
                return {"pass": False, "got": "the PQL in value doesn't compile: " + bad2}
            return {"pass": r["prompt"] == r2["prompt"], "got": r["prompt"]}
        if check == "tidy":
            return {"pass": r["canonical"] == value.strip(), "got": r["canonical"]}
        if check == "steps":
            got = "; ".join(" ▷ ".join(s) for s in r["steps"])
            want = "; ".join(" ▷ ".join(re.split(r"\s*(?:▷|\|>|>>)\s*", part.strip())) for part in value.split(";"))
            return {"pass": got == want, "got": got}
        if check == "tokens≤":
            return {"pass": r["tokens_prompt"] <= float(value), "got": f"{r['tokens_prompt']} tokens"}
        if check == "warns":
            ws = " · ".join(r["warnings"])
            return {"pass": bool(r["warnings"]) and value in ws, "got": ws or "no warnings"}
        if check == "prompt":
            return {"pass": r["prompt"] == value, "got": r["prompt"]}
    except Exception as e:
        return {"pass": False, "got": f"{type(e).__name__}: {e}"}


def lock_value(t):
    r, bad = _compile(t.get("pql") or "")
    c = t.get("check")
    if c == "error":
        return bad.splitlines()[0] if bad else None
    if r is None:
        return None
    return {"tidy": r["canonical"], "prompt": r["prompt"], "tokens≤": str(r["tokens_prompt"]),
            "steps": "; ".join(" ▷ ".join(s) for s in r["steps"])}.get(c)


def details(t):
    r, bad = _compile(t.get("pql") or "")
    if r is None:
        return {"error": bad}
    return {"prompt": r["prompt"], "tidy": r["canonical"], "steps": "; ".join(" ▷ ".join(s) for s in r["steps"]),
            "tokens": r["tokens_prompt"], "warnings": r["warnings"]}


def metrics(tests):
    import time
    pq = pr = n = bad = 0
    t0 = time.perf_counter()
    for t in tests:
        r, err = _compile(t.get("pql") or "")
        if r is None:
            bad += 1
            continue
        n += 1; pq += r["tokens_pql"]; pr += r["tokens_prompt"]
    ms = (time.perf_counter() - t0) * 1000
    return {"lines": n, "bad": bad, "tokens_pql": pq, "tokens_prompt": pr, "ratio": round(pr / pq, 1) if pq else None,
            "saved_pct": round(100 * (pr - pq) / pr) if pr else None, "compile_ms": round(ms / max(1, n + bad), 2)}


def run_suite(tests):
    pql.LIB = pql.load_library()
    out = [dict(t, **run_test(t), lock=lock_value(t), now=details(t)) for t in tests]
    return {"results": out, "passed": sum(x["pass"] for x in out), "total": len(out), "metrics": metrics(tests)}


def _safe(name):
    name = re.sub(r"[^\w\- ]+", "", str(name)).strip()
    if not name:
        raise ValueError("give the suite a name (letters, numbers, spaces, - or _)")
    return name


def list_suites():
    os.makedirs(SUITES, exist_ok=True)
    out = []
    for f in sorted(os.listdir(SUITES)):
        if f.endswith(".json"):
            with open(os.path.join(SUITES, f), encoding="utf-8") as fh:
                d = json.load(fh)
            out.append({"name": f[:-5], "tests": d.get("tests", [])})
    return out


def save_suite(name, tests):
    name = _safe(name)
    os.makedirs(SUITES, exist_ok=True)
    keep = [dict({k: str(t.get(k) or "") for k in ("name", "pql", "check", "value")}, **({"wish": True} if t.get("wish") else {}))
            for t in tests]
    with open(os.path.join(SUITES, name + ".json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"name": name, "tests": keep}, fh, ensure_ascii=False, indent=1)
    return {"name": name, "count": len(keep)}


def delete_suite(name):
    p = os.path.join(SUITES, _safe(name) + ".json")
    if os.path.exists(p):
        os.remove(p)
    return {"deleted": name}


HISTORY = os.environ.get("PQL_BENCH_HISTORY") or os.path.join(HERE, "bench_history.jsonl")


def record(suite, r, path=None, now=None):
    import time
    path = path or HISTORY
    now = now or time.time()
    row = {"t": round(now), "at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)), "suite": suite,
           "passed": r["passed"], "total": r["total"],
           "failed": [x.get("name") or x.get("pql", "")[:50] for x in r["results"] if not x["pass"] and not x.get("wish")],
           "wish_failed": sum(1 for x in r["results"] if not x["pass"] and x.get("wish"))}
    m = r.get("metrics") or {}
    if m:
        row.update(ratio=m.get("ratio"), compile_ms=m.get("compile_ms"))
    last = next((h for h in reversed(history(path)) if h["suite"] == suite), None)
    same = last and all(last.get(k) == row[k] for k in ("passed", "total", "failed", "wish_failed"))
    if same and now - last["t"] < 86400:
        return None
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def history(path=None, suite=None):
    path = path or HISTORY
    out = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    h = json.loads(line)
                except ValueError:
                    continue
                if not suite or h.get("suite") == suite:
                    out.append(h)
    return out


def coverage(suites=None):
    pql.LIB = pql.load_library()
    seen = set()
    for s in (suites if suites is not None else list_suites()):
        for t in s["tests"]:
            r, bad = _compile(t.get("pql") or "")
            if r:
                for st in r["steps"]:
                    seen.update(st)
    verbs = [v["verb"] for v in pql.LIB["verbs"]]
    return {"covered": [v for v in verbs if v in seen], "missing": [v for v in verbs if v not in seen], "total": len(verbs)}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    want = [w for w in sys.argv[1:] if not w.startswith("--")]
    if want[:1] == ["history"]:
        for h in history(suite=want[1] if len(want) > 1 else None)[-40:]:
            print(f"{h['at']}  {h['suite']}: {h['passed']}/{h['total']}" + (f"  failed: {', '.join(h['failed'])}" if h["failed"] else "")
                  + (f"  prompt/PQL {h['ratio']}x" if h.get("ratio") else ""))
        sys.exit(0)
    if want[:1] == ["coverage"]:
        c = coverage()
        print(f"{len(c['covered'])}/{c['total']} stdlib verbs have a bench test" + (f"; missing: {', '.join(c['missing'])}" if c["missing"] else ""))
        sys.exit(1 if c["missing"] else 0)
    fails = 0
    for s in list_suites():
        if want and s["name"] not in want:
            continue
        r = run_suite(s["tests"])
        if "--no-log" not in sys.argv:
            record(s["name"], r)
        m = r["metrics"]
        print(f"== {s['name']}: {r['passed']}/{r['total']}  (prompt {m['tokens_prompt']} tokens from PQL {m['tokens_pql']}: {m['ratio']}x, "
              f"{m['compile_ms']} ms a line)")
        for x in r["results"]:
            print(("PASS " if x["pass"] else "FAIL ") + (x["name"] or x["pql"][:50]) + ("" if x["pass"] else f"  [{x['got'][:200]}]"))
        fails += r["total"] - r["passed"]
    sys.exit(1 if fails else 0)
