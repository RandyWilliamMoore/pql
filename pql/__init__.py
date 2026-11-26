import difflib
import glob
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def load_library(path=os.path.join(HERE, "stdlib.json")):
    with open(path, encoding="utf-8") as f:
        lib = json.load(f)
    lib["by_name"] = {}
    for v in lib["verbs"]:
        lib["by_name"][v["verb"]] = v
        lib["by_name"].setdefault(v["word"].upper().replace(" ", "-"), v)
    return lib


LIB = load_library()


class PQLError(ValueError):
    def __init__(self, msg, pos, text):
        line = text.count("\n", 0, pos) + 1
        start = text.rfind("\n", 0, pos) + 1
        end = text.find("\n", pos)
        src = text[start:end if end >= 0 else len(text)]
        col = pos - start
        super().__init__(f"line {line}, col {col + 1}: {msg}\n  {src}\n  {' ' * col}^")
        self.msg, self.pos, self.line, self.col = msg, pos, line, col + 1


SYMBOLS = [("::=", "DEFINE"), ("≜", "DEFINE"), ("⊢", "RULE"), ("|-", "RULE"), ("⇒", "WHEN"), ("=>", "WHEN"), ("□", "ALWAYS"), ("¬", "NEVER"), (":=", "ASSIGN"), ("||", "PAR"), ("‖", "PAR"), ("↻", "LOOP"), ("?", "IF"), ("|>", "THEN"), (">>", "THEN"), ("▷", "THEN"), ("<<", "COMPOSE"), ("∘", "COMPOSE"),
           ("->", "OUT"), ("→", "OUT"), ("<=", "OP"), (">=", "OP"), ("!=", "OP"), ("≤", "OP"), ("≥", "OP"), ("≠", "OP"),
           ("<", "OP"), (">", "OP"), ("=", "EQ"), ("∀", "FORALL"), ("∃", "EXISTS"), ("∈", "IN"), (":", "COLON"),
           ("(", "LP"), (")", "RP"), ("[", "LB"), ("]", "RB"), (",", "COMMA"), ("|", "OR"), (";", "SEP")]
WORDS = {"each": "FORALL", "forall": "FORALL", "any": "EXISTS", "exists": "EXISTS", "in": "IN", "loop": "LOOP", "always": "ALWAYS", "never": "NEVER"}
OP_NORM = {"<=": "≤", ">=": "≥", "!=": "≠"}
KIND_NAMES = {"IDENT": "a verb or name", "GLYPH": "a verb or name", "STR": "a \"quoted text\"", "NUM": "a number",
              "PATH": "an @path", "VAR": "a $variable", "RB": "']'", "RP": "')'", "LB": "'['", "LP": "'('",
              "DEFINE": "'≜' (or ::=)", "IN": "'in' (or ∈)", "COLON": "':'", "COMMA": "','", "EQ": "'='"}
STEP_JOINERS = {"THEN", "PAR", "COMPOSE", "OUT", "WHEN", "RULE", "DEFINE", "ALWAYS", "NEVER", "IF", "COLON", "LOOP", "OR"}
OP_WORDS = {"≤": "at most", "≥": "at least", "<": "under", ">": "over", "=": "", "≠": "anything but"}
TOKEN_RE = re.compile(r"""
    (?P<ws>[ \t\r]+) | (?P<comment>--[^\n]*) | (?P<nl>\n)
  | (?P<path>@(?:"(?:[^"\\]|\\.)*"|(?:[^\s,()\[\];:]|:(?=[\\/]))+))
  | (?P<glyph>⟦[^⟧\n]+⟧)
  | (?P<var>\$[A-Za-z_]\w*)
  | (?P<str>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
  | (?P<num>\d+(?:\.\d+)?(?:[a-z](?![\w-]))?)
  | (?P<ident>[A-Za-z_]\w*(?:-[A-Za-z]\w*)*)
""", re.X)


def tokenize(text):
    toks, i, depth = [], 0, 0
    while i < len(text):
        m = TOKEN_RE.match(text, i)
        if m:
            kind, val = m.lastgroup, m.group()
            if kind == "nl":
                if depth == 0:
                    toks.append(("SEP", "\n", i))
            elif kind == "ident" and val.lower() in WORDS:
                toks.append((WORDS[val.lower()], val, i))
            elif kind == "str":
                toks.append(("STR", _unquote(val), i))
            elif kind == "path":
                toks.append(("PATH", _unquote(val[1:]) if val[1:2] == '"' else val[1:], i))
            elif kind not in ("ws", "comment"):
                toks.append((kind.upper(), val, i))
            i = m.end()
            continue
        for sym, kind in SYMBOLS:
            if text.startswith(sym, i):
                depth += kind in ("LP", "LB")
                depth -= kind in ("RP", "RB")
                toks.append((kind, OP_NORM.get(sym, sym), i))
                i += len(sym)
                break
        else:
            raise PQLError(f"unexpected character {text[i]!r}", i, text)
    toks.append(("END", "", len(text)))
    return toks


def _unquote(s):
    return re.sub(r"\\([\"'\\])", r"\1", s[1:-1])


class Parser:
    def __init__(self, text, macros=None):
        self.text, self.toks, self.i = text, tokenize(text), 0
        self.macros = {} if macros is None else macros
        self.depth = 0

    def peek(self, k=0):
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def take(self, *kinds):
        t = self.peek()
        if kinds and t[0] not in kinds:
            want = " or ".join(dict.fromkeys(KIND_NAMES.get(k, k.lower()) for k in kinds))
            got = repr(t[1]) if t[0] != "END" else "the end"
            hint = ""
            if t[0] == "END" and self.i and self.toks[self.i - 1][0] in STEP_JOINERS:
                hint = f"; a step is missing after {self.toks[self.i - 1][1]!r}"
            elif kinds[0] in ("RB", "RP"):
                hint = f"; a {'[' if kinds[0] == 'RB' else '('} opened earlier isn't closed yet"
            raise PQLError(f"expected {want}, found {got}{hint}", t[2], self.text)
        self.i += 1
        return t

    def program(self):
        stmts = []
        while self.peek()[0] != "END":
            if self.peek()[0] == "SEP":
                self.i += 1
                continue
            stmts.append(self.statement())
            if self.peek()[0] not in ("SEP", "END"):
                t = self.peek()
                raise PQLError(f"unexpected {t[1]!r}; start a new statement on a new line or after ';'", t[2], self.text)
        if not stmts:
            raise PQLError("nothing to compile", 0, self.text)
        return stmts

    def statement(self):
        if self.peek()[0] in ("IDENT", "GLYPH") and self.peek(1)[0] == "RULE":
            rid = self.take()[1]
            self.take()
            when = None
            if self.peek()[0] in ("STR", "IDENT") and self.peek(1)[0] == "WHEN":
                when = self.take()[1]
                self.take()
            mode = "always"
            if self.peek()[0] in ("ALWAYS", "NEVER"):
                mode = self.take()[0].lower()
            if mode == "never" and self.peek()[0] in ("IDENT", "GLYPH"):
                key = self.peek()[1] if self.peek()[0] == "GLYPH" else self.peek()[1].upper()
                if key not in self.macros and key not in LIB.get("macros", {}):
                    at = self.i
                    first = self.looped(set())
                    if self.peek()[0] == "THEN" and len(first) == 1 and not first[0].get("kind"):
                        first[0]["never"] = True
                        self.take()
                        return {"rule": rid, "when": when, "mode": "always", "body": first + self.chain(set())}
                    self.i = at
            return {"rule": rid, "when": when, "mode": mode, "body": self.chain(set())}
        if self.is_definition():
            nt = self.take("IDENT", "GLYPH")
            name = nt[1] if nt[0] == "GLYPH" else nt[1].upper()
            if nt[0] == "IDENT" and name in LIB["by_name"]:
                raise PQLError(f"{nt[1]!r} is already a verb in the library; pick another name", nt[2], self.text)
            params = []
            if self.peek()[0] == "LP":
                self.take()
                while self.peek()[0] != "RP":
                    params.append(self.take("IDENT")[1])
                    if self.peek()[0] != "COMMA":
                        break
                    self.take()
                self.take("RP")
            self.take("DEFINE")
            self.defining = name
            body = self.chain(set(params))
            self.defining = None
            self.macros[name] = {"params": params, "body": body, "does": None}
            return {"define": name, "params": params, "body": body}
        st = {"assign": None, "quant": None, "out": None}
        if self.peek()[0] == "VAR" and self.peek(1)[0] == "ASSIGN":
            st["assign"] = self.take()[1]
            self.take()
        if self.peek()[0] in ("FORALL", "EXISTS"):
            q = self.take()[0]
            var = self.take("IDENT")[1]
            self.take("IN")
            st["quant"] = {"kind": q, "var": var, "over": self.target()}
            self.take("COLON")
        st["chain"] = self.chain({st["quant"]["var"]} if st["quant"] else set())
        if self.peek()[0] == "OUT":
            self.take()
            t = self.take("IDENT")
            if t[1].lower() not in LIB["outputs"]:
                raise PQLError(f"unknown output type {t[1]!r}; use one of: {', '.join(LIB['outputs'])}", t[2], self.text)
            st["out"] = t[1].lower()
        return st

    def defined_later(self, key, pos):
        toks = self.toks
        for j, tk in enumerate(toks):
            if tk[2] <= pos or tk[0] not in ("IDENT", "GLYPH"):
                continue
            if (tk[1] if tk[0] == "GLYPH" else tk[1].upper()) != key:
                continue
            k = j + 1
            if k < len(toks) and toks[k][0] == "LP":
                while k < len(toks) and toks[k][0] not in ("RP", "END"):
                    k += 1
                k += 1
            if k < len(toks) and toks[k][0] == "DEFINE":
                return tk[2]
        return None

    def is_definition(self):
        if self.peek()[0] not in ("IDENT", "GLYPH"):
            return False
        k = 1
        if self.peek(1)[0] == "LP":
            while self.peek(k)[0] not in ("RP", "END"):
                k += 1
            k += 1
        return self.peek(k)[0] == "DEFINE"

    def chain(self, bound):
        steps = self.unit(bound)
        while True:
            k = self.peek()[0]
            if k == "THEN":
                self.take()
                steps += self.unit(bound)
            elif k == "IF":
                self.take()
                yes = self.unit(bound)
                no = []
                if self.peek()[0] == "COLON":
                    self.take()
                    no = self.unit(bound)
                steps.append({"kind": "if", "yes": yes, "no": no})
            else:
                return steps

    def unit(self, bound):
        branches = [self.composed(bound)]
        while self.peek()[0] == "PAR":
            self.take()
            branches.append(self.composed(bound))
        if len(branches) > 1:
            return [{"kind": "par", "branches": branches}]
        return branches[0]

    def composed(self, bound):
        terms = [self.looped(bound)]
        while self.peek()[0] == "COMPOSE":
            self.take()
            terms.append(self.looped(bound))
        return [s for t in terms[::-1] for s in t]

    def looped(self, bound):
        steps = self.term(bound)
        if self.peek()[0] == "LOOP":
            t = self.take()
            n = self.take("NUM", "STR")
            if n[0] == "NUM":
                if not re.fullmatch(r"\d+", n[1]) or not 1 <= int(n[1]) <= 100:
                    raise PQLError("↻ takes a whole number of times from 1 to 100, or \"a condition to stop at\"", n[2], self.text)
                return [{"kind": "loop", "body": steps, "times": int(n[1]), "until": None}]
            return [{"kind": "loop", "body": steps, "times": None, "until": n[1]}]
        return steps

    def term(self, bound):
        if self.peek()[0] == "LP":
            self.take()
            steps = self.chain(bound)
            self.take("RP")
            return steps
        if self.peek()[0] == "NEVER":
            nt = self.take()
            if self.peek()[0] not in ("IDENT", "GLYPH"):
                raise PQLError("¬ inside a chain covers one verb step, like ¬ DO[\"...\"]", nt[2], self.text)
            steps = self.term(bound)
            if len(steps) != 1 or steps[0].get("kind") or steps[0].get("never"):
                raise PQLError("¬ inside a chain covers one verb step, not a macro, a group or another ¬", nt[2], self.text)
            steps[0]["never"] = True
            return steps
        t = self.take("IDENT", "GLYPH")
        key = t[1] if t[0] == "GLYPH" else t[1].upper()
        if key in self.macros or key in LIB.get("macros", {}):
            return self.call_macro(key, t, bound)
        verb = LIB["by_name"].get(key)
        if not verb:
            if key == getattr(self, "defining", None):
                raise PQLError(f"macro {t[1]!r} is used inside its own definition; a macro can't call itself (to repeat steps, use ↻)", t[2], self.text)
            later = self.defined_later(key, t[2])
            if later is not None:
                line = self.text.count(chr(10), 0, later) + 1
                raise PQLError(f"macro {t[1]!r} is defined further down (line {line}); move its ≜ line above its first use", t[2], self.text)
            names = list(LIB["by_name"]) + list(LIB.get("macros", {})) + list(self.macros)
            close = difflib.get_close_matches(key, names, n=3, cutoff=0.5)
            hint = f"; did you mean {', '.join(close)}?" if close else "; see the library for the verbs"
            raise PQLError(f"unknown verb {t[1]!r}{hint}", t[2], self.text)
        step = {"verb": verb["verb"], "args": [], "mods": []}
        self.args_mods(step, bound)
        return [step]

    def args_mods(self, step, bound):
        if self.peek()[0] == "LP":
            self.take()
            while self.peek()[0] != "RP":
                if self.peek()[0] == "IDENT" and self.peek(1)[0] in ("EQ", "OP"):
                    step["mods"].append(self.mod())
                else:
                    step["args"].append(self.target(bound))
                if self.peek()[0] != "COMMA":
                    break
                self.take()
            self.take("RP")
        if self.peek()[0] == "LB":
            self.take()
            while self.peek()[0] != "RB":
                step["mods"].append(self.mod())
                if self.peek()[0] != "COMMA":
                    break
                self.take()
            self.take("RB")

    def call_macro(self, key, t, bound):
        m = self.macros.get(key)
        if m is None:
            spec = LIB["macros"][key]
            sub = Parser(spec["body"], macros=self.macros)
            sub.depth = self.depth + 1
            body = sub.chain(set(spec.get("params", [])))
            if sub.peek()[0] != "END":
                raise PQLError(f"library macro {key} has a broken body", t[2], self.text)
            m = {"params": spec.get("params", []), "body": body, "does": spec.get("does")}
        if key in self.macros:
            self.macros[key]["used"] = True
        if self.depth > 8:
            raise PQLError(f"{key} calls itself too deeply", t[2], self.text)
        call = {"args": [], "mods": []}
        self.args_mods(call, bound)
        loose = []
        if not m["params"] and call["args"]:
            loose, call["args"] = call["args"], []
        if len(call["args"]) > len(m["params"]):
            raise PQLError(f"{key} takes {len(m['params'])} input(s): {', '.join(m['params']) or 'none'}", t[2], self.text)
        given = dict(zip(m["params"], call["args"]))

        def sub(steps):
            out = []
            for s in steps:
                s = json.loads(json.dumps(s))
                if s.get("kind") is None:
                    s["args"] = [given.get(a["name"], {"kind": "input"}) if a["kind"] == "item" and a["name"] in m["params"] else a
                                 for a in s["args"]]
                    s["from"] = key
                for k in ("body", "yes", "no"):
                    if k in s:
                        s[k] = sub(s[k])
                if "branches" in s:
                    s["branches"] = [sub(b) for b in s["branches"]]
                out.append(s)
            return out
        steps = sub(m["body"])
        if loose:
            first = _verb_steps(steps)[0]
            first["args"] = loose + first["args"]
        if call["mods"]:
            last = _verb_steps(steps)[-1]
            last["mods"] = last["mods"] + call["mods"]
        call_text = key + (f"({', '.join(_c_tgt(a) for a in loose + call['args'])})" if loose or call["args"] else "")             + (f"[{', '.join(_c_mod(x) for x in call['mods'])}]" if call["mods"] else "")
        return [{"kind": "macro", "name": key, "does": m.get("does"), "body": steps, "call": call_text, "given": bool(loose or call["args"])}]

    def target(self, bound=frozenset()):
        t = self.take("PATH", "VAR", "STR", "IDENT")
        if t[0] == "IDENT":
            if t[1] == "_":
                return {"kind": "input"}
            if t[1] not in bound:
                raise PQLError(f"{t[1]!r} isn't defined here; use @path for a file, \"...\" for text, or $name for a result",
                               t[2], self.text)
            return {"kind": "item", "name": t[1]}
        return {"kind": {"PATH": "path", "VAR": "var", "STR": "text"}[t[0]], "value": t[1]}

    def mod(self):
        if self.peek()[0] == "STR":
            return {"name": None, "op": None, "value": [("str", self.take()[1])]}
        name = self.take("IDENT")[1].lower()
        if self.peek()[0] in ("EQ", "OP"):
            op = self.take()[1]
            vals = [self.atom()]
            while self.peek()[0] == "OR":
                self.take()
                vals.append(self.atom())
            return {"name": name, "op": op, "value": vals}
        return {"name": name, "op": None, "value": []}

    def atom(self):
        t = self.take("NUM", "IDENT", "STR", "PATH")
        return (t[0].lower(), t[1])


def parse(text):
    return Parser(text).program()


def _value(vals):
    out = []
    for kind, v in vals:
        if kind == "num":
            m = re.fullmatch(r"(\d+(?:\.\d+)?)([a-z])?", v)
            unit = LIB["units"].get(m.group(2) or "", m.group(2) or "")
            if m.group(1) == "1" and m.group(2) in LIB["units"]:
                unit = unit[:-1]
            out.append(f"{m.group(1)} {unit}".strip())
        elif kind == "path":
            out.append(f"the file `{v}`")
        elif kind == "str":
            out.append(v)
        else:
            out.append(v.replace("_", " "))
    return " or ".join(out) if len(out) > 1 else (out[0] if out else "")


def _mod_text(m, warnings):
    for kind, v in m["value"] or []:
        if kind == "num" and re.fullmatch(r"[\d.]+[a-z]", v) and v[-1] not in LIB["units"]:
            units = ", ".join(f"{k}={w}" for k, w in LIB["units"].items())
            warnings.append(f"unit {v[-1]!r} in {v} isn't a PQL unit ({units}); it was passed through as the bare letter")
    if m["name"] is None:
        return _value(m["value"]).rstrip(".") + "."
    spec = LIB["mods"].get(m["name"])
    if spec is None:
        close = difflib.get_close_matches(m["name"], LIB["mods"], n=2, cutoff=0.75)
        if not m["value"]:
            if close:
                warnings.append(f"[{m['name']}] was read as focus={m['name']}; did you mean the modifier {' or '.join(close)}?")
            return LIB["mods"]["focus"]["says"].format(value=m["name"].replace("_", " "), op="")
        close = difflib.get_close_matches(m["name"], LIB["mods"], n=2, cutoff=0.6)
        hint = f"; did you mean {' or '.join(close)}?" if close else ""
        warnings.append(f"modifier {m['name']!r} isn't in the library; it was passed through as written{hint}")
        return f"{m['name']}: {OP_WORDS[m['op']]} {_value(m['value'])}".replace("  ", " ") + "."
    if not m["value"] and "{value}" in spec["says"]:
        warnings.append(f"modifier {m['name']!r} needs a value, like {m['name']}=...")
        return ""
    op = OP_WORDS.get(m["op"] or "=", "")
    text = spec["says"].format(op=op, value=_value(m["value"]))
    return re.sub(r" {2,}", " ", text)


def _input_text(a, names):
    k = a["kind"]
    if k == "path":
        v = a["value"]
        return f"all files matching `{v}`, taken together" if any(c in v for c in "*?") else f"the file `{v}`"
    if k == "text":
        return f'the text "{a["value"]}"'
    if k == "var":
        if a["value"] not in names:
            raise ValueError(f"{a['value']} is used before it is defined")
        return f"result {names[a['value']]}"
    if k == "item":
        return f"the current item ({a['name']})"
    return "the input given after this prompt"


def _verb_steps_in(steps, where=None):
    out = []
    for s in steps:
        k = s.get("kind")
        if k is None:
            out.append((s, where))
        elif k == "par":
            for b in s["branches"]:
                out += _verb_steps_in(b, where)
        elif k == "if":
            out += _verb_steps_in(s["yes"], where) + _verb_steps_in(s["no"], where)
        else:
            out += _verb_steps_in(s["body"], s["name"] if k == "macro" else where)
    return out


def _verb_steps(steps):
    out = []
    for s in steps:
        k = s.get("kind")
        if k is None:
            out.append(s)
        elif k == "par":
            for b in s["branches"]:
                out += _verb_steps(b)
        elif k == "if":
            out += _verb_steps(s["yes"]) + _verb_steps(s["no"])
        else:
            out += _verb_steps(s["body"])
    return out


def _last_out(steps):
    s = steps[-1]
    k = s.get("kind")
    if k is None:
        return LIB["by_name"][s["verb"]]["out"]
    if k == "par":
        return "md"
    if k == "if":
        return _last_out(s["yes"])
    return _last_out(s["body"])


FREE_LABEL = "Specifically:"


def _sentence(t):
    first, nxt = (t.split(" ", 2) + ["", ""])[:2]
    w = first.rstrip(":,;.")
    if (t[:1].islower() and not re.search(r"[./\\_:(0-9]", w) and not w.startswith("-")
            and not nxt.startswith("-")):
        return t[0].upper() + t[1:]
    return t


def _step_text(n, step, on, names, warnings, said=None, ban=False):
    v = LIB["by_name"][step["verb"]]
    def does():
        if said is None:
            return v["does"] + " "
        said[v["verb"]] = said.get(v["verb"], 0) + 1
        return "" if said[v["verb"]] > 1 else v["does"] + " "
    def mod(m):
        t = _mod_text(m, warnings)
        if t and m["name"] is None:
            return f"{FREE_LABEL} {t}" if v["verb"] != "DO" else _sentence(t)
        return t
    if step.get("never") or ban:
        mods = " ".join(t for t in (mod(m) for m in step["mods"]) if t)
        ins = [_input_text(a, names) for a in step["args"]]
        what = (f"[{v['word']} on {' and '.join(ins)}] " if ins else "") + ("" if v["verb"] == "DO" else does())
        if ban:
            return f"{n}. Never (¬ {v['verb']}): {what}{mods}".strip()
        return f"{n}. NEVER (¬ {v['verb']}), at any point in these steps: {what}{mods}".strip()
    head = f"{n}. {v['word'].capitalize()} ({v['verb']}): "
    ins = [_input_text(a, names) for a in step["args"]]
    if ins:
        head += f"[on {' and '.join(ins) if on == 'start' else on + ', and ' + ' and '.join(ins)}] "
    elif on == "start":
        head += "[on the input given after this prompt] "
    elif on != "the result of the step before":
        head += f"[on {on}] "
    mods = " ".join(t for t in (mod(m) for m in step["mods"]) if t)
    return (head + does() + mods).strip()


def _render(steps, label, on, names, warnings, ind="", said=None, ban=False):
    lines, here_next = [], on
    for i, s in enumerate(steps, 1):
        n = f"{label}{i}"
        here = here_next
        here_next = here if s.get("never") else "the result of the step before"
        k = s.get("kind")
        if k is None:
            lines.append(ind + _step_text(n, s, here, names, warnings, said, ban))
        elif k == "par":
            lines.append(ind + f"{n}. Do these separately, each on {_on_words(here)}; then pass all of their results on, labelled:")
            for j, b in enumerate(s["branches"]):
                lines += _render(b, f"{n}{'abcdefghij'[j]}.", here, names, warnings, ind + "  ", said)
        elif k == "loop":
            how = (f"Repeat these {s['times']} times" if s["times"] else
                   f"Repeat these until {s['until'].rstrip('.')} (at most 10 rounds; say how many it took)")
            lines.append(ind + f"{n}. {how}, each round working on the result of the round before (the first on {_on_words(here)}):")
            lines += _render(s["body"], f"{n}.", "the result of the round before", names, warnings, ind + "  ", said)
        elif k == "if":
            lines.append(ind + f"{n}. If the step before answered yes, do:")
            lines += _render(s["yes"], f"{n}y.", "what the step before worked on", names, warnings, ind + "  ", said)
            if s["no"]:
                lines.append(ind + "   Otherwise, do:")
                lines += _render(s["no"], f"{n}n.", "what the step before worked on", names, warnings, ind + "  ", said)
            else:
                lines.append(ind + "   Otherwise, stop here and say why.")
        elif k == "macro":
            on_txt = "" if s.get("given") else f", on {_on_words(here)}"
            lines.append(ind + f"{n}. {s['name']}" + (f" ({s['does'].rstrip('.')})" if s.get("does") else "") + f"{on_txt}, in these steps:")
            lines += _render(s["body"], f"{n}.", here, names, warnings, ind + "  ", said, ban)
    return lines


def _on_words(on):
    return "the input given after this prompt" if on == "start" else on


def _statement(st, k, names, warnings):
    steps = st["chain"]
    vs = _verb_steps(steps)
    words = " → ".join(LIB["by_name"][s["verb"]]["word"] for s in vs)
    lines = [f"Task{' ' + str(k) if k else ''}: {words}."]
    q = st["quant"]
    if q:
        over = _input_text(q["over"], names).replace(", taken together", "")
        if q["kind"] == "FORALL":
            lines.append(f"Do the steps below for each item ({q['var']}) in {over}, separately. Label each result with its item.")
        else:
            lines.append(f"Decide whether at least one item ({q['var']}) in {over} satisfies the steps below. "
                         "Answer yes or no first, then name every item that does.")
    nested = any(s.get("kind") for s in steps)
    lines.append("Steps (each step works on the result of the step before):" if len(steps) > 1 or nested else "Step:")
    lines += _render(steps, "", "start", names, warnings)
    out = st["out"] or _last_out(steps) or "text"
    lines.append(f"Output: {LIB['outputs'][out]}. Return only the output, with no preamble.")
    if st["assign"]:
        names[st["assign"]] = f"R{len(names) + 1}"
        lines.append(f"Call this result {names[st['assign']]}; later tasks refer to it by that name.")
    return "\n".join(lines)


NEG_TEXT = re.compile(r"\s*(never|don't|do not|don’t)\s+", re.I)
NO_VERB = re.compile(r"(?i:his|her|their|my|your|our|its|the|a|an|any|this|that|these|those)\b"
                     r"|[A-Z]")


def _rule(st, names, warnings, said=None):
    head = f"Rule {st['rule']}" + (f", when {st['when'].rstrip('.')}" if st["when"] else "")
    head += ": always do these steps:" if st["mode"] == "always" else ": never do any of these:"
    n_steps = len(_verb_steps(st["body"]))
    if st["mode"] == "never" and n_steps > 1:
        warnings.append(f"rule {st['rule']}: ¬ covers all {n_steps} steps (never do ANY of them); "
                        "to forbid only one, make it a □ rule and put ¬ on that step alone (□ A ▷ ¬ B)")
    if st["mode"] == "never" and any(s.get("never") for s in _verb_steps(st["body"])):
        warnings.append(f"rule {st['rule']}: a ¬ step inside a ¬ rule reads as a double negative; use □ for the rule")
    if st["mode"] == "always":
        def _key(s):
            txt = next((v for m in s["mods"] if m["name"] is None for t, v in m["value"] if t == "str"), "")
            rest = [(m["name"], m["op"], [(t, " ".join(str(v).lower().split())) for t, v in m["value"]]) for m in s["mods"] if m["name"]]
            return (s["verb"], " ".join(txt.lower().split()), json.dumps([s.get("target"), rest], sort_keys=True))
        vs = _verb_steps(st["body"])
        neg = {_key(s) for s in vs if s.get("never")}
        for k in dict.fromkeys(_key(s) for s in vs if not s.get("never") and _key(s) in neg):
            lab = k[0] + (f"[\"{k[1][:30]}\"]" if k[1] else "")
            warnings.append(f"rule {st['rule']}: it says both {lab} and never {lab}; "
                            "the model gets an order and its ban, so drop one or tell them apart with focus=")
    for s, mac in _verb_steps_in(st["body"]):
        txt = next((v for m in s["mods"] if m["name"] is None for t, v in m["value"] if t == "str"), "")
        neg = NEG_TEXT.match(txt)
        part = None
        if not neg:
            part = next((p.strip() for p in txt.split(";")[1:] if NEG_TEXT.match(p)), None)
            neg = part and NEG_TEXT.match(part)
        if s["verb"] == "DO" and not s.get("never") and st["mode"] == "always" and neg:
            where = f"macro {mac} (used by rule {st['rule']})" if mac else f"rule {st['rule']}"
            ban = (part or txt)[neg.end():]
            if NO_VERB.match(ban):
                w = (f"{where}: DO[\"{txt[:30]}...\"] hides a ban with no verb ('never {ban[:20]}...'); "
                     f"when you split it, put the verb back: ¬ DO[\"<verb> {ban[:30]}...\"]")
            elif part:
                w = (f"{where}: DO[\"{txt[:30]}...\"] hides a ban after its ';'; "
                     f"split it into its own ▷ ¬ step: ¬ DO[\"{part[neg.end():][:30]}...\"]")
            else:
                w = (f"{where}: DO[\"{txt[:30]}...\"] hides a ban in its text; "
                     f"write it as a ¬ step: ¬ DO[\"{txt[neg.end():][:30]}...\"]")
            if not any(x.endswith(w.split(": ", 1)[1]) and x.startswith(f"macro {mac} ") for x in warnings if mac):
                warnings.append(w)
    return "\n".join([head] + _render(st["body"], "", "the work at hand", names, warnings, "  ", said,
                                          ban=st["mode"] == "never"))


def _c_tgt(a):
    k = a["kind"]
    if k == "path":
        return "@" + (f'"{a["value"]}"' if re.search(r"[\s,()\[\];]", a["value"]) else a["value"])
    return {"var": lambda: a["value"], "text": lambda: json.dumps(a["value"], ensure_ascii=False),
            "item": lambda: a["name"], "input": lambda: "_"}[k]()


def _c_val(vals):
    return "|".join(json.dumps(v, ensure_ascii=False) if k == "str" else ("@" + v if k == "path" else v) for k, v in vals)


def _c_mod(m):
    if m["name"] is None:
        return _c_val(m["value"])
    return m["name"] + ((m["op"] + _c_val(m["value"])) if m["op"] else "")


def _c_chain(steps, top=False):
    parts = []
    for s in steps:
        k = s.get("kind")
        if k is None:
            parts.append(("¬ " if s.get("never") else "") + s["verb"] + (f"({', '.join(_c_tgt(a) for a in s['args'])})" if s["args"] else "")
                         + (f"[{', '.join(_c_mod(m) for m in s['mods'])}]" if s["mods"] else ""))
        elif k == "par":
            parts.append("(" + " ‖ ".join(_c_group(b) for b in s["branches"]) + ")")
        elif k == "loop":
            parts.append(_c_group(s["body"]) + " ↻ " + (str(s["times"]) if s["times"] else json.dumps(s["until"], ensure_ascii=False)))
        elif k == "if":
            yes = _c_group(s["yes"]) + (" : " + _c_group(s["no"]) if s["no"] else "")
            parts[-1:] = [(parts[-1] if parts else "") + " ? " + yes]
        elif k == "macro":
            parts.append(s["call"])
    return " ▷ ".join(parts)


def _c_group(steps):
    t = _c_chain(steps)
    return t if len(steps) == 1 and steps[0].get("kind") in (None, "macro") else f"({t})"


def canonical(stmts):
    lines = []
    for st in stmts:
        if "rule" in st:
            w = ('"' + st["when"].replace('\\', '\\\\').replace('"', '\\"') + '" ⇒ ') if st["when"] else ""
            lines.append(f"{st['rule']} ⊢ {w}{'□' if st['mode'] == 'always' else '¬'} " + _c_chain(st["body"]))
            continue
        if "define" in st:
            lines.append(st["define"] + (f"({', '.join(st['params'])})" if st["params"] else "") + " ≜ " + _c_chain(st["body"]))
            continue
        line = f"{st['assign']} := " if st["assign"] else ""
        if st["quant"]:
            q = st["quant"]
            line += f"{'∀' if q['kind'] == 'FORALL' else '∃'} {q['var']} ∈ {_c_tgt(q['over'])} : "
        line += _c_chain(st["chain"], True)
        lines.append(line + (f" → {st['out']}" if st["out"] else ""))
    return "\n".join(lines)


def estimate_tokens(text):
    return max(1, round(len(text.encode("utf-8")) / 4))


USE_LINE = re.compile(r'^[ \t]*USE[ \t]+"([^"\n]+)"[ \t]*(?:--[^\n]*)?$', re.M)


def _find_pql(name, base):
    if os.path.isabs(name):
        return name if os.path.isfile(name) else None
    for d in [base, os.getcwd(), HERE, os.path.dirname(HERE)]:
        if d and os.path.isfile(os.path.join(d, name)):
            return os.path.join(d, name)
    return None


def expand_uses(text, base=None, _seen=None):
    seen = set() if _seen is None else _seen
    def one(m):
        path = _find_pql(m.group(1), base)
        if not path:
            raise PQLError(f"USE: can't find {m.group(1)!r}", m.start(1), text)
        key = os.path.normcase(os.path.abspath(path))
        if key in seen:
            return ""
        seen.add(key)
        with open(path, encoding="utf-8") as f:
            sub = expand_uses(f.read(), os.path.dirname(path), seen)
        return canonical([st for st in parse(sub) if "define" in st])
    return USE_LINE.sub(one, text)




DEF_LINE = re.compile(r"^[ \t]*([A-Z][A-Z0-9_]*)[ \t]*(?:\([^)\n]*\))?[ \t]*≜", re.M)


def compile_pql(text, base=None):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    own =DEF_LINE.findall(text)
    warnings = [f"line {text.count(chr(10), 0, at) + 1}: empty {'path @' if k == 'PATH' else 'text'} \"\" says nothing; "
                f"write the words, or leave the quotes out" for k, v, at in tokenize(text) if k in ("STR", "PATH") and not v.strip()]
    mine = text
    text = expand_uses(text, base)
    p = Parser(text)
    stmts = p.program()
    names, parts = {}, []
    seen = {}
    for st in stmts:
        key = ("rule", st["rule"]) if "rule" in st else ("macro", st["define"]) if "define" in st else None
        if key in seen:
            warnings.append(f"{key[0]} {key[1]} is defined twice; the later one {'replaces' if key[0] == 'macro' else 'sits beside'} "
                            f"the earlier one. Give each its own {'id' if key[0] == 'rule' else 'name'}")
        elif key:
            seen[key] = 1
    for name in dict.fromkeys(own):
        if name in p.macros and not p.macros[name].get("used"):
            warnings.append(f"macro {name} is defined but nothing uses it, so its steps never reach the prompt; "
                            f"call it from a rule or task, or delete it")
    runs =[st for st in stmts if "define" not in st and "rule" not in st]
    rules = [st for st in stmts if "rule" in st]
    if rules:
        said = {}
        body = "\n".join(_rule(st, names, warnings, said) for st in rules)
        once = ("A verb's meaning is spelled out at its first use; later steps give only its name.\n"
                if any(c > 1 for c in said.values()) else "")
        parts.append("Standing rules (follow every one of these for everything below, and for all later work):\n" + once + body)
    for k, st in enumerate(runs, 1):
        try:
            parts.append(_statement(st, k if len(runs) > 1 else 0, names, warnings))
        except ValueError as e:
            raise PQLError(str(e), 0, text)
    prompt = "\n\n".join(parts) if parts else "(Only definitions so far: use a defined name in a line below them.)"
    if not runs and rules:
        prompt += "\n\nNo task yet: keep these rules in mind and wait for the task."
    try:
        hints = suggest(mine)
    except Exception:
        hints = []
    return {"prompt": prompt, "canonical": canonical(stmts), "warnings": warnings, "flow": flow(text, stmts), "suggest": hints,
            "steps": [[s["verb"] for s in _verb_steps(st["chain"])] for st in runs],
            "tokens_pql": estimate_tokens(text), "tokens_prompt": estimate_tokens(prompt)}


SYMBOL_SAYS = {"ASSIGN": ":= name a result, used later as $name", "THEN": "▷ then: the next verb works on this result",
               "COMPOSE": "∘ compose, maths order: f ∘ g runs g first", "OUT": "→ output type", "OP": "a comparison in a modifier",
               "EQ": "= sets a modifier's value", "FORALL": "∀ for each item, separately", "EXISTS": "∃ is it true for at least one item?",
               "IN": "∈ in", "COLON": ": then the steps for each item", "LP": "( inputs", "RP": ") end of inputs",
               "LB": "[ modifiers", "RB": "] end of modifiers", "COMMA": ", next one", "OR": "| or", "SEP": "; next statement",
               "PAR": "‖ at the same time: both on the same input, separately", "LOOP": "↻ repeat: n times, or until a condition",
               "IF": "? if the step before says yes … : otherwise …", "DEFINE": "≜ is defined as: a new name for a whole process",
               "RULE": "⊢ a standing rule: its id, then what always (□) or never (¬) to do", "WHEN": "⇒ when this happens, then the rule applies",
               "ALWAYS": "□ always do this", "NEVER": "¬ never do this"}


def highlight(text):
    spans, i, inb, prev = [], 0, 0, None
    defined = {m.group(1).upper() if not m.group(1).startswith("⟦") else m.group(1)
               for m in re.finditer(r"^\s*(\w+|⟦[^⟧\n]+⟧)\s*(?:\([^)]*\))?\s*(?:≜|::=)", text, re.M)}
    while i < len(text):
        m = TOKEN_RE.match(text, i)
        if m:
            kind, val, end = m.lastgroup, m.group(), m.end()
            cls, tip = kind, ""
            if kind == "comment":
                tip = "a comment; ignored"
            elif kind == "glyph":
                cls, tip = "macro", f"{val}: a defined name" + (" (defined above)" if val in defined else "")
            elif kind == "path":
                tip = f"input: the file(s) {val[1:]}"
            elif kind == "var":
                tip = f"{val}: a named result"
            elif kind == "str":
                tip = "a free instruction" if inb else "text"
            elif kind == "num":
                mm = re.fullmatch(r"(\d+(?:\.\d+)?)([a-z])?", val)
                tip = f"{mm.group(1)} {LIB['units'].get(mm.group(2) or '', '')}".strip()
            elif kind == "ident":
                low = val.lower()
                if low in WORDS:
                    cls, tip = "sym", SYMBOL_SAYS[WORDS[low]]
                elif prev == "OUT" and low in LIB["outputs"]:
                    cls, tip = "out", f"output: {LIB['outputs'][low]}"
                elif inb and prev in ("LB", "COMMA") and low in LIB["mods"]:
                    cls, tip = "mod", f"{low}: {LIB['mods'][low]['does']}"
                elif inb and prev in ("LB", "COMMA"):
                    cls, tip = "mod", f"{val}: shorthand for focus={val}"
                elif inb:
                    cls, tip = "ident", "a modifier value"
                elif val.upper() in defined or val.upper() in LIB.get("macros", {}):
                    mm_ = LIB.get("macros", {}).get(val.upper())
                    cls, tip = "macro", f"{val.upper()}: " + (f"library macro, {mm_['does']} = {mm_['body']}" if mm_ else "defined in this PQL")
                elif val.upper() in LIB["by_name"]:
                    v = LIB["by_name"][val.upper()]
                    cls, tip = "verb", f"{v['verb']} · {v['word']}: {v['does']}"
                else:
                    cls, tip = "name", f"{val}: an item name"
            if kind not in ("ws", "nl"):
                spans.append([i, end, cls, tip])
                if kind != "comment":
                    prev = "ID" if kind == "ident" else kind.upper()
            i = end
            continue
        for sym, kind in SYMBOLS:
            if text.startswith(sym, i):
                inb += (kind == "LB") - (kind == "RB")
                spans.append([i, i + len(sym), "sym", SYMBOL_SAYS.get(kind, "")])
                prev, i = kind, i + len(sym)
                break
        else:
            spans.append([i, i + 1, "bad", f"unexpected character {text[i]!r}"])
            i += 1
    return spans


def _flow_steps(steps):
    out = []
    for s in steps:
        k = s.get("kind")
        if k is None:
            v = LIB["by_name"][s["verb"]]
            mods = []
            for m in s["mods"]:
                val = "|".join(x[1] for x in m["value"])
                if m["name"] is None:
                    mods.append({"text": f'"{val}"', "does": "a free instruction"})
                else:
                    spec = LIB["mods"].get(m["name"])
                    mods.append({"text": m["name"] + ((m["op"] or "") + val if m["op"] else ""),
                                 "does": spec["does"] if spec else f"focus on {m['name']}"})
            out.append({"kind": "verb", "verb": v["verb"], "word": ("never " if s.get("never") else "") + v["word"], "cat": v["cat"], "does": v["does"],
                        "on": [_flow_tgt(a) for a in s["args"]], "mods": mods, "never": bool(s.get("never"))})
        elif k == "par":
            out.append({"kind": "par", "branches": [_flow_steps(b) for b in s["branches"]]})
        elif k == "loop":
            out.append({"kind": "loop", "times": s["times"], "until": s["until"], "body": _flow_steps(s["body"])})
        elif k == "if":
            out.append({"kind": "if", "yes": _flow_steps(s["yes"]), "no": _flow_steps(s["no"])})
        elif k == "macro":
            out.append({"kind": "macro", "name": s["name"], "does": s.get("does"), "body": _flow_steps(s["body"])})
    return out


def _flow_tgt(a):
    return {"path": lambda: a["value"], "var": lambda: a["value"], "text": lambda: f'"{a["value"]}"',
            "item": lambda: a["name"], "input": lambda: "the input"}[a["kind"]]()


def _says(nodes):
    parts = []
    for s in nodes:
        k = s["kind"]
        if k == "verb":
            parts.append(s["word"] + (" " + ", ".join(s["on"]) if s["on"] else "") + (f" ({'; '.join(m['text'] for m in s['mods'])})" if s["mods"] else ""))
        elif k == "par":
            parts.append("at the same time " + " and separately ".join(f"[{_says(b)}]" for b in s["branches"]))
        elif k == "loop":
            parts.append(f"[{_says(s['body'])}] " + (f"{s['times']} times" if s["times"] else f"until {s['until']}"))
        elif k == "if":
            parts[-1:] = [(parts[-1] if parts else "check") + f"; if yes [{_says(s['yes'])}]" + (f", if not [{_says(s['no'])}]" if s["no"] else ", if not stop")]
        elif k == "macro":
            parts.append(f"{s['name']} [{_says(s['body'])}]")
    return ", then ".join(parts)


def flow(text, stmts=None):
    out = []
    for st in stmts if stmts is not None else parse(text):
        if "rule" in st:
            nodes = _flow_steps(st["body"])
            out.append({"rule": st["rule"], "when": st["when"], "mode": st["mode"], "steps": nodes,
                        "says": f"Rule {st['rule']}: " + (f"when {st['when']}, " if st["when"] else "") +
                                ("always " if st["mode"] == "always" else "never ") + _says(nodes) + "."})
            continue
        if "define" in st:
            nodes = _flow_steps(st["body"])
            out.append({"define": st["define"], "params": st["params"], "steps": nodes,
                        "says": f"Define {st['define']}" + (f"({', '.join(st['params'])})" if st["params"] else "") + f" as: {_says(nodes)}."})
            continue
        nodes = _flow_steps(st["chain"])
        o = st["out"] or _last_out(st["chain"]) or "text"
        q = st["quant"]
        quant = {"kind": "each" if q["kind"] == "FORALL" else "any", "var": q["var"], "over": _flow_tgt(q["over"])} if q else None
        says = (f"For each {quant['var']} in {quant['over']}: " if quant and quant["kind"] == "each"
                else f"Is there any {quant['var']} in {quant['over']} where: " if quant else "") + _says(nodes)
        says = says[0].upper() + says[1:] + f". Answer as {LIB['outputs'][o]}." + (f" Save it as {st['assign']}." if st["assign"] else "")
        out.append({"assign": st["assign"], "quant": quant, "steps": nodes, "out": {"type": o, "desc": LIB["outputs"][o]}, "says": says})
    return out




































GLOSS_RE = re.compile(r"(?m)^-- VERB ([A-Z][A-Z0-9_]*): (.*?)\s*$")


def verbs_used(text):
    codes = {v["verb"] for v in LIB["verbs"]}
    toks = [t for t in tokenize(text.replace("\r\n", "\n")) if t[0] != "SEP"]
    used = []
    for i, (k, v, _) in enumerate(toks):
        if k == "IDENT" and v in codes and v != "DO" and v not in used and \
                not (i + 1 < len(toks) and toks[i + 1][0] in ("DEFINE", "RULE")):
            used.append(v)
    return used


def gloss(text):
    return "\n".join(f"-- VERB {c}: {LIB['by_name'][c]['does']}" for c in verbs_used(text))


def gloss_check(text):
    have = dict(GLOSS_RE.findall(text))
    used = verbs_used(text)
    missing = [c for c in used if c not in have]
    stale = [c for c in used if c in have and have[c] != LIB["by_name"][c]["does"]]
    return missing, stale, [c for c in have if c not in used]
















_DEF_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(⊢|≜)")


def _drop_comment(s):
    q = esc = False
    for i, ch in enumerate(s):
        if esc:
            esc = False
        elif ch == "\\" and q:
            esc = True
        elif ch == '"':
            q = not q
        elif not q and s.startswith("--", i):
            return s[:i].rstrip()
    return s


def _pql_entries(text):
    out = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("--"):
            continue
        s = _drop_comment(s)
        m = _DEF_RE.match(s)
        key = (m.group(1) + (" (macro)" if m.group(2) == "≜" else "")) if m else s
        out[key] = s
    return out


def _span(a, b, ctx=25):
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    q = 0
    while q < min(len(a), len(b)) - p and a[-1 - q] == b[-1 - q]:
        q += 1
    pre = ("…" if p > ctx else "") + a[max(0, p - ctx):p]
    post = a[len(a) - q:][:ctx] + ("…" if q > ctx else "")
    return f"{pre}[-{a[p:len(a) - q]}-]{{+{b[p:len(b) - q]}+}}{post}"


def change_keys(ta, tb):
    ea, eb = _pql_entries(ta), _pql_entries(tb)
    return ([k for k in eb if k not in ea], [k for k in ea if k not in eb],
            [k for k in eb if k in ea and ea[k] != eb[k]])


def change_summary(ta, tb):
    short = lambda k: "USE" if k.startswith("USE ") else k
    a, r, c = change_keys(ta, tb)
    return ", ".join(["+" + short(k) for k in a] + ["-" + short(k) for k in r] + ["~" + short(k) for k in c]) or "(none)"


def diff_versions(path_a, path_b):
    ta, tb = (open(p, encoding="utf-8").read() for p in (path_a, path_b))
    ea, eb = _pql_entries(ta), _pql_entries(tb)
    na, nb = os.path.basename(path_a), os.path.basename(path_b)
    added, removed, changed = change_keys(ta, tb)
    out = [f"{na} → {nb}: {len(added)} added, {len(removed)} removed, {len(changed)} changed; "
           f"{len(ta):,} → {len(tb):,} chars ({len(tb) - len(ta):+,})"]
    clip = lambda s: s if len(s) <= 200 else s[:197] + "..."
    show = lambda k, e: clip(e[k]) if k == e[k] else f"{k}: {clip(e[k])}"
    out += [f"+ {show(k, eb)}" for k in added]
    out += [f"- {show(k, ea)}" for k in removed]
    out += [f"~ {k}: {clip(_span(ea[k], eb[k]))}" for k in changed]
    if not (added or removed or changed):
        out.append("(no rule or macro changed; only comments or spacing)")
    return "\n".join(out)




















def reference():
    def worked(example):
        try:
            return compile_pql(example)["prompt"]
        except PQLError as e:
            return f"(this example doesn't compile: {e})"
    syntax = [dict(x, prompt=worked(x["ex"])) for x in LIB.get("syntax", [])]
    cats = []
    for cat, does in LIB["categories"].items():
        vs = []
        for v in LIB["verbs"]:
            if v["cat"] != cat:
                continue
            ex = f"{v['verb']}(@notes.md)"
            vs.append(dict(v, sig=f"{v['verb']}(inputs)[modifiers]" + (f" → {v['out']}" if v["out"] else ""),
                           example=ex, prompt=worked(ex)))
        cats.append({"cat": cat, "does": does, "verbs": vs})
    macros = []
    for name, m in LIB.get("macros", {}).items():
        ex = f"{name}(@notes.md)"
        macros.append(dict(m, name=name, sig=f"{name}({', '.join(m.get('params', []))})", example=ex, prompt=worked(ex)))
    return {"version": LIB["version"], "counts": {"verbs": len(LIB["verbs"]), "categories": len(LIB["categories"]),
            "macros": len(LIB.get("macros", {})), "modifiers": len(LIB["mods"]), "outputs": len(LIB["outputs"])},
            "syntax": syntax, "categories": cats, "macros": macros, "mods": LIB["mods"], "outputs": LIB["outputs"], "units": LIB["units"]}


def explain(name, files=None):
    def worked(example):
        try:
            return compile_pql(example)["prompt"]
        except PQLError as e:
            return f"(this example doesn't compile: {e})"
    key = name.strip()
    up = key.upper().replace(" ", "-")
    v = LIB["by_name"].get(up)
    if v:
        ex = f"{v['verb']}(@notes.md)"
        return "\n".join([f"{v['verb']} ({v['word']}): verb, {v['cat']}" + (f", gives {v['out']}" if v["out"] else ""),
                          f"  {v['does']}", f"  example: {ex}", "  compiles to:", "    " + worked(ex).replace("\n", "\n    ")])
    m = LIB.get("macros", {}).get(up)
    if m:
        ex = f"{up}(@notes.md)"
        return "\n".join([f"{up}({', '.join(m.get('params', []))}): macro", f"  {m.get('does', '')}", f"  ≜ {m['body']}",
                          f"  example: {ex}", "  compiles to:", "    " + worked(ex).replace("\n", "\n    ")])
    if key.lower() in LIB["mods"]:
        md = LIB["mods"][key.lower()]
        return f"[{key.lower()}]: modifier, {md['does']}\n  says: {md['says']}"
    if key.lower() in LIB["outputs"]:
        return f"→ {key.lower()}: output type, {LIB['outputs'][key.lower()]}"
    for s in LIB.get("syntax", []):
        if key in (s["id"], s["sym"]) or key in s.get("ascii", "").replace(",", " ").split():
            return "\n".join([f"{s['sym']}: {s['name']} (ascii: {s.get('ascii', '-')})", f"  {s['means']}",
                              f"  example: {s['ex']}", "  compiles to:", "    " + worked(s["ex"]).replace("\n", "\n    ")])
    um = re.fullmatch(r"(\d*\.?\d*)([a-z])", key.lower())
    if um and um.group(2) in LIB["units"]:
        u, n = um.group(2), um.group(1) or "3"
        ex = f"SUM(@notes.md)[{'budget' if u in 'mh' else 'len'}≤{n}{u}]"
        others = ", ".join(f"{k}={w}" for k, w in LIB["units"].items())
        return "\n".join([f"{u}: unit, {LIB['units'][u]} (a number's last letter in a modifier value: {n}{u})",
                          f"  all units: {others}", f"  example: {ex}", "  compiles to:", "    " + worked(ex).replace("\n", "\n    ")])
    cats = LIB.get("categories", {})
    if key.lower() in cats:
        members = [v["verb"] for v in LIB["verbs"] if v["cat"] == key.lower()]
        return "\n".join([f"{key.lower()}: verb category, {len(members)} verbs", f"  {cats[key.lower()]}",
                          "  verbs: " + ", ".join(members)])
    found = explain_in_files(key, files)
    if found:
        return found
    names = list(LIB["by_name"]) + list(LIB.get("macros", {})) + list(LIB["mods"]) + list(LIB["outputs"]) + list(cats)
    names += [n for f in _explain_files(files) for n in _file_names(f)]
    close = difflib.get_close_matches(up, names, n=3, cutoff=0.5) + difflib.get_close_matches(key.lower(), names, n=3, cutoff=0.5)
    close = list(dict.fromkeys(close))[:3]
    raise KeyError(f"{name!r} isn't a verb, macro, modifier, output type, unit, category or symbol in the library, "
                   f"nor a macro or rule id in {', '.join(os.path.basename(f) for f in _explain_files(files))}"
                   + (f"; did you mean {', '.join(close)}?" if close else ""))


FILE_RULE = re.compile(r"^[ \t]*([A-Za-z][A-Za-z0-9_]*)[ \t]*(?:⊢|\|-)", re.M)


def _explain_files(files=None):
    if files:
        return list(files)
    return sorted(glob.glob("*.pql"))


def _file_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n").replace("\r", "\n")


def _file_names(path):
    try:
        t = _file_text(path)
    except OSError:
        return []
    return DEF_LINE.findall(t) + FILE_RULE.findall(t)


def explain_in_files(name, files=None):
    for path in _explain_files(files):
        try:
            text = _file_text(path)
        except OSError:
            continue
        hit = [("macro", m.start(1)) for m in DEF_LINE.finditer(text) if m.group(1) == name]
        hit += [("rule", m.start(1)) for m in FILE_RULE.finditer(text) if m.group(1) == name]
        if not hit:
            continue
        kind, at = hit[0]
        line_no = text.count("\n", 0, at) + 1
        src = text.splitlines()[line_no - 1].strip()
        try:
            full = expand_uses(text, os.path.dirname(os.path.abspath(path)))
            defs = "\n".join(l for l in full.splitlines() if DEF_LINE.match(l))
            if kind == "macro":
                params = re.match(r"[A-Z0-9_]*[ \t]*\(([^)]*)\)", src)
                n = len([x for x in params.group(1).split(",") if x.strip()]) if params else 0
                run = name + (f"({', '.join(['@notes.md'] * n)})" if n else "")
            else:
                run = src
            out = compile_pql(defs + "\n" + run)["prompt"]
        except PQLError as e:
            out = f"(doesn't compile on its own: {e})"
        rel = os.path.relpath(path, os.path.dirname(HERE)).replace(os.sep, "/")
        rest = [os.path.relpath(f, os.path.dirname(HERE)).replace(os.sep, "/") for f in _explain_files(files)
                if f != path and name in _file_names(f)]
        return "\n".join([f"{name}: {kind} defined in {rel} line {line_no}", f"  {src}"]
                         + ([f"  also defined in: {', '.join(rest)} (--file PATH explains that one)"] if rest else [])
                         + ["  compiles to:", "    " + out.replace("\n", "\n    ")])
    return None

def verb_share(text):
    codes = {v["verb"] for v in LIB["verbs"]}
    toks = [t for t in tokenize(text.replace("\r\n", "\n")) if t[0] != "SEP"]
    typed = do = 0
    for i, (k, v, _) in enumerate(toks):
        if k != "IDENT" or v not in codes or (i + 1 < len(toks) and toks[i + 1][0] in ("DEFINE", "RULE")):
            continue
        if v == "DO":
            do += 1
        else:
            typed += 1
    return {"typed": typed, "do": do, "do_share": round(do / (typed + do), 2) if typed + do else None}


PHRASAL_PARTICLES = {"on", "up", "out", "off", "down", "away", "back", "upon"}
LISTENERS = {"me", "us", "him", "her", "them", "you"}


def _phrasal_sense(ws, txt):
    if len(ws) > 1 and ws[1] in PHRASAL_PARTICLES:
        return True
    m = re.match(r"\s*[A-Za-z][\w'-]*\s+(?:it|this|that|them|these|those)\s+to\s+([A-Za-z]+)", txt)
    return bool(m and (m.group(1)[0].isupper() or m.group(1).lower() in LISTENERS))


GATE_RX = re.compile(r"\b(?:only (?:once|when|after|if|while|with)|until|unless|whenever|when|"
                     r"(?<!check )(?<!see )(?<!ask )(?<!test )(?<!verify )(?<!know )(?<!tell )(?<!whether )if)\b", re.I)


def _rule_start(toks, i):
    j = i
    while j > 0 and toks[j - 1][0] != "SEP":
        j -= 1
    return j


def suggest(text):
    words = {v["word"].lower().replace(" ", "-"): v for v in LIB["verbs"] if v["verb"] != "DO"}
    text = text.replace("\r\n", "\n")
    keep = {}
    for n, ln in enumerate(text.split("\n"), 1):
        m = re.search(r"--\s*keep\s+DO\b\s*:?\s*([A-Z][\w-]*(?:\s*,\s*[A-Z][\w-]*)*)?", ln)
        if m:
            keep[n] = set(re.split(r"\s*,\s*", m.group(1))) if m.group(1) else None
    def verb_of(txt):
        ws = re.findall(r"[A-Za-z][A-Za-z'-]*", txt.lower())
        v = next((u for u in LIB["verbs"] if any(re.search(p, txt.strip(), re.I) for p in u.get("same_sense", ()))), None)
        if not v:
            v = (words.get("-".join(ws[:2])) if len(ws) > 1 else None) or (words.get(ws[0]) if ws else None)
        if v and not re.search(r"[\s-]", v["word"]) and _phrasal_sense(ws, txt):
            v = None
        if v and any(re.search(p, txt.strip(), re.I) for p in v.get("other_sense", ())):
            v = None
        return v

    toks, out = tokenize(text), []
    for i in range(len(toks) - 2):
        if toks[i][:2] == ("IDENT", "DO") and toks[i + 1][0] == "LB" and toks[i + 2][0] == "STR":
            txt = toks[i + 2][1]
            line = text.count("\n", 0, toks[i][2]) + 1
            parts = [(None, txt)] + [(p.strip(), p.strip()) for p in txt.split(";")[1:] if p.strip()]
            for part, seg in parts:
                if part and re.match(r"([A-Z]{2,}\b|\S+\s+(=|and|or|is|are|go|goes)\b)", seg):
                    continue
                v = verb_of(seg)
                if v and not (line in keep and (keep[line] is None or v["verb"] in keep[line])):
                    h = {"line": line, "text": txt, "verb": v["verb"], "word": v["word"], "does": v["does"]}
                    if part:
                        h["part"] = part
                    g = GATE_RX.search(part or txt.split(";")[0])
                    if g:
                        h["gate"] = g.group(0)
                    if part and any(t[0] == "NEVER" for t in toks[_rule_start(toks, i):i]):
                        h["neg"] = True
                    out.append(h)
    return out


def library():
    return {k: LIB[k] for k in ("version", "categories", "outputs", "mods", "units", "verbs", "macros", "syntax")}




def looks_like_file(arg):
    a = arg.strip()
    return bool(a) and "\n" not in a and os.path.isfile(a) and (a.lower().endswith(".pql") or "/" in a or "\\" in a)


USAGE = """PQL (Prompt Query Language) compiler.  Full grammar: GRAMMAR.md

  pql "<PQL>"                compile PQL to a plain-English prompt (or pipe it on stdin)
  pql --fmt "<PQL>"          print the tidied (canonical) PQL instead of the prompt
  pql --file PATH            compile a file; its USE lines look next to it first
                             (a lone existing .pql path, or one with a / or \\, is taken as --file PATH)
  pql --diff OLD NEW         what changed, rule by rule, between two versions of a .pql file
  pql --explain NAME         what one verb, word, macro, modifier, unit, category, symbol, or a .pql file's own macro or rule id means, with a worked example
  pql --suggest PATH         DO["..."] steps a library verb could say better (candidates, you judge)
  pql --gloss PATH           '-- VERB X: meaning' lines for every library verb the file uses
  pql --help                 this list"""


CLI_FLAGS = ("--fmt", "--file", "--explain", "--suggest", "--gloss", "--diff", "--help", "-h")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = list(sys.argv[1:] if argv is None else argv)
    if "--help" in args or "-h" in args:
        print(USAGE)
        sys.exit(0)
    _unk = [a for a in args if re.fullmatch(r"--?[A-Za-z][\w-]*", a) and a not in CLI_FLAGS]
    if _unk:
        sys.exit(f"PQL: unknown option {_unk[0]}\n\n{USAGE}")
    fmt = "--fmt" in args
    base = None
    if "--explain" in args:
        try:
            print(explain(args[args.index("--explain") + 1], [args[args.index("--file") + 1]] if "--file" in args else None))
        except (KeyError, IndexError) as e:
            sys.exit(f"PQL explain: {e.args[0] if isinstance(e, KeyError) else 'usage: pql --explain NAME'}")
        sys.exit(0)
    if "--gloss" in args:
        try:
            with open(args[args.index("--gloss") + 1], encoding="utf-8") as f:
                print(gloss(f.read()))
        except (OSError, IndexError) as e:
            sys.exit(f"PQL gloss: {e if isinstance(e, OSError) else 'usage: pql --gloss PATH'}")
        sys.exit(0)
    if "--suggest" in args:
        try:
            with open(args[args.index("--suggest") + 1], encoding="utf-8") as f:
                hits = suggest(f.read())
        except (OSError, IndexError) as e:
            sys.exit(f"PQL suggest: {e if isinstance(e, OSError) else 'usage: pql --suggest PATH'}")
        for h in hits:
            where = f"part \"{h['part'][:50]}\" after ';' (split it into its own ▷ step) " if h.get("part") else ""
            print(f"line {h['line']}: DO[\"{h['text'][:50]}{'...' if len(h['text']) > 50 else ''}\"] {where}-> {h['verb']} ({h['word']}): {h['does']}")
            if h.get("gate"):
                print(f"    gated by '{h['gate']}': a rule about when, not an order. Swap only with the condition as a guard"
                      f" (\"<condition>\" ⇒ {h['verb']}[...]) or keep DO; the verb alone reads as do it now")
            if h.get("neg"):
                print(f"    under ¬: split out inside this rule it reads 'never {h['word']}'. If this part is an order (not the"
                      f" forbidden act), give it its own □ rule ({h['verb']}[...]) or keep DO")
        print(f"{len(hits)} candidate(s). Check each verb's meaning fits before swapping; same word, different sense stays DO"
              " (end that line with '-- keep DO NAME' so reruns skip it).")
        sys.exit(0)
    if "--diff" in args:
        try:
            i = args.index("--diff")
            print(diff_versions(args[i + 1], args[i + 2]))
        except (OSError, IndexError) as e:
            sys.exit(f"PQL diff error: {e} (usage: pql --diff OLD.pql NEW.pql)")
        sys.exit(0)
    _pos = [a for a in args if a != "--fmt"]
    if "--file" not in args and len(_pos) == 1 and looks_like_file(_pos[0]):
        args = ["--file", _pos[0]] + (["--fmt"] if fmt else [])
    if "--file" in args:
        i = args.index("--file")
        try:
            base = os.path.dirname(os.path.abspath(args[i + 1]))
            with open(args[i + 1], encoding="utf-8") as f:
                src = f.read()
        except (OSError, IndexError) as e:
            sys.exit(f"PQL file error: {e if isinstance(e, OSError) else 'usage: pql --file PATH'}")
        args = args[:i] + args[i + 2:]
    else:
        src = " ".join(a for a in args if a != "--fmt")
        if not src.strip() and not (sys.stdin is None or sys.stdin.isatty()):
            src = sys.stdin.read()
        if not src.strip():
            sys.exit(f"PQL: nothing to compile (give a PQL line, a .pql path or pipe PQL on stdin)\n\n{USAGE}")
    try:
        r = compile_pql(src, base)
    except PQLError as e:
        sys.exit(f"PQL error, {e}")
    print(r["canonical"] if fmt else r["prompt"])
    for w in r["warnings"]:
        print("warning:", w, file=sys.stderr)


if __name__ == "__main__":
    main()
