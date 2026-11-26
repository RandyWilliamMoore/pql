import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN = os.path.join(HERE, "frozen_v1.0.json")


def grammar_block(text):
    m = re.search(r"```\n(statement\s*:=.*?)```", text, re.S)
    return m.group(1) if m else ""


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def snapshot(grammar_text=None, lib=None):
    if grammar_text is None:
        with open(os.path.join(HERE, "GRAMMAR.md"), encoding="utf-8") as fh:
            grammar_text = fh.read()
    if lib is None:
        with open(os.path.join(HERE, "pql", "stdlib.json"), encoding="utf-8") as fh:
            lib = json.load(fh)
    g = grammar_block(grammar_text)
    return {"version": str(lib.get("version")), "grammar_sha": _sha(g) if g else None,
            "syntax_sha": _sha(json.dumps(lib.get("syntax"), ensure_ascii=False, sort_keys=True)),
            "verbs": {v["verb"]: v["word"] for v in lib["verbs"]}}


def check(frozen=None, now=None):
    if frozen is None:
        with open(FROZEN, encoding="utf-8") as fh:
            frozen = json.load(fh)
    now = now or snapshot()
    out = []
    if not now["version"].startswith(frozen["version"].split(".")[0] + "."):
        out.append(f"stdlib version {now['version']} is not a {frozen['version'].split('.')[0]}.x version")
    if now["grammar_sha"] != frozen["grammar_sha"]:
        out.append("the grammar block in GRAMMAR.md changed" if now["grammar_sha"] else "the grammar block in GRAMMAR.md is missing")
    if now["syntax_sha"] != frozen["syntax_sha"]:
        out.append("stdlib.json's syntax table changed")
    for v, w in frozen["verbs"].items():
        if v not in now["verbs"]:
            out.append(f"verb {v} was removed")
        elif now["verbs"][v] != w:
            out.append(f"verb {v}'s word changed: {w} -> {now['verbs'][v]}")
    return out


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--write" in sys.argv:
        s = snapshot()
        with open(FROZEN, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(s, fh, ensure_ascii=False, indent=1)
        print(f"wrote {FROZEN}: v{s['version']}, {len(s['verbs'])} verbs")
        sys.exit(0)
    bad = check()
    print("\n".join(bad) if bad else "frozen parts unchanged")
    sys.exit(1 if bad else 0)
