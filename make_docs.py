import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pql

OUT = os.path.join(HERE, "doc", "reference.md")


def anchor(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-")


def build():
    R = pql.reference()
    c = R["counts"]
    L = [f"# PQL Standard Library Reference (v{R['version']})", "",
         "Prompt Query Language: one short line compiles to one full, exact prompt. This page lists everything the language "
         "has, the way the Python docs list the standard library. It is generated from `stdlib.json` by `make_docs.py`, so it "
         "always matches the language. New to PQL? Start with the [Guide](guide.md). Why it exists: the [Whitepaper](whitepaper.md).", "",
         f"**{c['verbs']} verbs** in {c['categories']} categories · **{c['macros']} standard macros** · "
         f"**{c['modifiers']} modifiers** · **{c['outputs']} output types**", "",
         "## Contents", "",
         "1. [Syntax: the pieces of a line](#syntax)",
         "2. [Verbs, by category](#verbs)"]
    for k in R["categories"]:
        L.append(f"   - [{k['cat']}](#cat-{anchor(k['cat'])}) ({len(k['verbs'])})")
    L += ["3. [Standard macros](#macros)", "4. [Modifiers](#modifiers)", "5. [Output types](#outputs)", "6. [Units](#units)", ""]

    L += ["<a id=\"syntax\"></a>", "## 1. Syntax: the pieces of a line", ""]
    for x in R["syntax"]:
        L += [f"### {x['name']}  `{x['sym']}`", "", x["means"], "", f"- ASCII: `{x['ascii']}`", f"- Example: `{x['ex']}`", "",
              "<details><summary>The prompt it compiles to</summary>", "", "```text", x["prompt"], "```", "", "</details>", ""]

    L += ["<a id=\"verbs\"></a>", "## 2. Verbs, by category", "",
          "Write a verb as its code (`REV`) or its word (`review`), any case. Inputs: `@file`, `\"text\"`, `$name`, `_`. "
          "With no inputs, the first verb takes the input given after the prompt and later verbs take the result before them.", ""]
    for k in R["categories"]:
        L += [f"<a id=\"cat-{anchor(k['cat'])}\"></a>", f"### {k['cat']}", "", k["does"], "",
              "| Code | Word | Output | Does |", "|---|---|---|---|"]
        for v in k["verbs"]:
            L.append(f"| [`{v['verb']}`](#{anchor('verb-' + v['verb'])}) | {v['word']} | {v['out'] or '(steers the steps after it)'} | {v['does']} |")
        L.append("")
        for v in k["verbs"]:
            L += [f"<a id=\"{anchor('verb-' + v['verb'])}\"></a>", f"#### `{v['verb']}` · {v['word']}", "",
                  f"`{v['sig']}`", "", v["does"], "", f"Example: `{v['example']}`", "",
                  "<details><summary>The prompt it compiles to</summary>", "", "```text", v["prompt"], "```", "", "</details>", ""]

    L += ["<a id=\"macros\"></a>", "## 3. Standard macros", "",
          "A macro is one name for a whole process. Use it like a verb. Define your own with `NAME(x) ≜ steps` "
          "(ASCII `::=`), or give it a symbol name like `⟦⚡⟧`. Modifiers on a macro call go to its last step.", "",
          "| Macro | Does | Expands to |", "|---|---|---|"]
    for m in R["macros"]:
        L.append(f"| `{m['sig']}` | {m['does']} | `{m['body']}` |")
    L.append("")
    for m in R["macros"]:
        L += [f"#### `{m['sig']}`", "", m["does"].rstrip(".") + ".", "", f"`{m['sig']} ≜ {m['body']}`", "",
              "<details><summary>The prompt " + m["example"] + " compiles to</summary>", "", "```text", m["prompt"], "```", "", "</details>", ""]

    L += ["<a id=\"modifiers\"></a>", "## 4. Modifiers", "",
          "Inside `[ ]` after a verb. `name=value`, `name≤value` / `≥` / `<` / `>` / `≠`, a bare word (short for `focus=word`), "
          "a bare flag, or a `\"free instruction\"`. `|` means or: `by=speed|cost`.", "",
          "| Modifier | What it does | What the prompt says |", "|---|---|---|"]
    for k, m in R["mods"].items():
        L.append(f"| `{k}` | {m['does']} | {m['says']} |")
    L += ["", "<a id=\"outputs\"></a>", "## 5. Output types", "", "After `→` at the end of a line.", "", "| Type | The answer comes as |", "|---|---|"]
    for k, d in R["outputs"].items():
        L.append(f"| `{k}` | {d} |")
    L += ["", "<a id=\"units\"></a>", "## 6. Units", "", "On numbers in modifiers: `len≤100w`.", "", "| Unit | Means |", "|---|---|"]
    for k, d in R["units"].items():
        L.append(f"| `{k}` | {d} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    text = build()
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old == text:
        print(f"{OUT} already up to date")
    else:
        with open(OUT, "w", encoding="utf-8", newline=chr(10)) as fh:
            fh.write(text)
        print(f"wrote {OUT} ({len(text.splitlines())} lines)")
