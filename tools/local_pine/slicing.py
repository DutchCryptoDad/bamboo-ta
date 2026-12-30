"""Conservative dataflow extraction for strategy review. Never execute source text."""

from collections import defaultdict
from dataclasses import dataclass
import json
import re

from .archive import VERSION
from .parser import Blocked, compile_source, statements

OUTPUTS = {
    "plot": "value",
    "plotchar": "marker",
    "plotshape": "marker",
    "plotarrow": "marker",
    "plotcandle": "bars",
    "plotbar": "bars",
    "alertcondition": "alert",
    "barcolor": "color",
    "bgcolor": "color",
}
IDENT = re.compile(r"[A-Za-z_]\w*$")


@dataclass
class Output:
    line: int
    name: str
    kind: str
    tokens: list[str]


def arguments(tokens):
    parts, current, depth = [], [], 0
    for t in tokens:
        depth += int(t in ("(", "[")) - int(t in (")", "]"))
        if depth < 0:
            raise Blocked("multiple statements")
        if depth == 0 and t == ",":
            parts.append(current)
            current = []
        else:
            current.append(t)
    if depth:
        raise Blocked("unbalanced arguments")
    positional, named = [], {}
    for arg in parts + [current]:
        if arg[1:2] == ["="]:
            named[arg[0]] = arg[2:]
        elif arg:
            positional.append(arg)
    return positional, named


def symbols(tokens):
    return {t for t in tokens if IDENT.fullmatch(t)}


def targets(tokens):
    if "=" not in tokens:
        return set()
    j = tokens.index("=")
    if not j or tokens[j + 1 : j + 2] == [">"] or "(" in tokens[:j]:
        return set()
    if tokens[0] == "[":
        return symbols(tokens[:j]) - {"_"}
    if tokens[j - 1] in (":", "+", "-", "*", "/", "%"):
        j -= 1
    return {tokens[j - 1]} if j and IDENT.fullmatch(tokens[j - 1]) else set()


def normalize(source):
    """Lower single-statement branches only. Preserve indentation elsewhere."""
    lines = source.splitlines()
    chunks = [
        (n, len(lines[n - 1]) - len(lines[n - 1].lstrip()), ts) for n, ts in statements(source)
    ]
    i = 0
    while i < len(chunks):
        n, indent, ts = chunks[i]
        i += 1
        if not indent and (ts[0] == "if" or ts[1:3] == ["=", "if"]) and i < len(chunks):
            _, level, yes = chunks[i]
            if level and (i + 1 == len(chunks) or not chunks[i + 1][1]):
                cond = ts[ts.index("if") + 1 :]
                has_else = i + 1 < len(chunks) and chunks[i + 1][2][:1] == ["else"]
                if (
                    has_else
                    and chunks[i + 1][2] == ["else"]
                    and i + 2 < len(chunks)
                    and (
                        chunks[i + 2][1] == level and (i + 3 == len(chunks) or not chunks[i + 3][1])
                    )
                ):
                    no = chunks[i + 2][2]
                    if ts[0] == "if" and yes[1:3] == [":", "="] and yes[:3] == no[:3]:
                        ts = yes[:3] + ["("] + cond + [")", "?"] + yes[3:] + [":"] + no[3:]
                        i += 3
                    elif ts[0] != "if" and "=" not in yes + no:
                        ts = ts[:2] + ["("] + cond + [")", "?"] + yes + [":"] + no
                        i += 3
                elif not has_else and ts[0] == "if":
                    if yes[1:3] == [":", "="]:
                        ts = yes[:3] + ["("] + cond + [")", "?"] + yes[3:] + [":", yes[0]]
                        i += 1
                    elif yes[:2] == ["alert", "("]:
                        ts = ["alertcondition", "("] + cond + [")"]
                        i += 1
        # A fill can contain nested plot calls instead of references to plot IDs.
        if not indent and ts[:2] == ["fill", "("] and ts[-1] == ")":
            try:
                pos, kw = arguments(ts[2:-1])
            except Blocked:
                # A line can contain several comma-separated fill calls.
                # Preserve the original tokens for the nested output check.
                yield n, indent, ts, False
                continue
            nested = [arg for arg in pos[:2] + list(kw.values()) if arg[:2] == ["plot", "("]]
            if nested:
                for arg in nested:
                    yield n, indent, arg, True
                continue
        yield n, indent, ts, False


def color_predicates(expr, guard=(), depth=0):
    """Emit each ternary test and the path under which it is reached."""
    if "?" not in expr:
        return
    if depth >= 16:
        raise Blocked("color nesting limit")
    while expr and expr[0] == "(" and expr[-1] == ")":
        level = 0
        for j, t in enumerate(expr):
            level += int(t == "(") - int(t == ")")
            if level == 0:
                break
        if j != len(expr) - 1:
            break
        expr = expr[1:-1]
    if expr[:2] == ["color.new", "("] and expr[-1:] == [")"]:
        pos, kw = arguments(expr[2:-1])
        for arg in pos + list(kw.values()):
            yield from color_predicates(arg, guard, depth + 1)
        return
    level = nesting = 0
    question = colon = None
    for j, t in enumerate(expr):
        level += int(t in ("(", "[")) - int(t in (")", "]"))
        if level == 0 and t == "?":
            if question is None:
                question = j
            nesting += 1
        elif level == 0 and t == ":":
            nesting -= 1
            if nesting == 0:
                colon = j
                break
    if not question or colon is None:
        raise Blocked("unsupported embedded color condition")
    condition = expr[:question]
    if "?" in condition:
        raise Blocked("compound color selector")
    test = ["(", *condition, ")"]
    prefix = [*guard, "and"] if guard else []
    yield prefix + test if guard else condition
    yield from color_predicates(expr[question + 1 : colon], prefix + test, depth + 1)
    yield from color_predicates(expr[colon + 1 :], prefix + ["not", *test], depth + 1)


class Slice:
    def __init__(self, source):
        # Keep established output names (including unnamed and duplicate plots).
        # The old parser is only a naming reference, never a shortcut past alerts.
        try:
            self.reserved = dict.fromkeys(compile_source(source)["outputs"])
        except Blocked:
            self.reserved = {}
        plot_names = iter(self.reserved)
        versions = VERSION.findall(source)
        if len(versions) != 1 or versions[0] not in list("123456") or len(source) > 250000:
            raise Blocked("source size or version")
        self.header = f'//@version={versions[0]}\nindicator("Numeric study")\n'
        self.defs = defaultdict(list)
        self.code = {}
        self.scoped = set()
        self.outputs = []
        self.omitted = []
        self.notes = set()
        self.functions = {}
        self.labels = set()
        colors = []
        switch = None
        for line, indent, tokens, nested in normalize(source):
            if switch and indent and (tokens[:2] == ["=", ">"] or tokens[1:3] == ["=", ">"]):
                self.code[switch].append(tokens)
                continue
            switch = None
            if (
                not indent
                and tokens[1:2] == ["("]
                and ")" in tokens
                and tokens[tokens.index(")") + 1 : tokens.index(")") + 3] == ["=", ">"]
            ):
                end = tokens.index(")")
                params, named = arguments(tokens[2:end])
                if not named and all(1 <= len(p) <= 2 and IDENT.fullmatch(p[-1]) for p in params):
                    self.functions[tokens[0]] = ([p[-1] for p in params], tokens[end + 3 :], line)
                continue
            lhs = targets(tokens)
            rhs = tokens[tokens.index("=") + 1 :] if lhs else tokens
            name = rhs[0] if rhs else ""
            if name in ("indicator", "study") and rhs[1:2] == ["("]:
                pos, kw = arguments(rhs[2:-1])
                if len(pos) > 3 or any(
                    k in kw and kw[k] not in (['""'], ["''"]) for k in ("resolution", "timeframe")
                ):
                    raise Blocked("study timeframe")
                continue
            if name in OUTPUTS and rhs[1:2] == ["("]:
                if indent or rhs[-1] != ")":
                    self.omitted.append((line, "scoped output"))
                    continue
                pos, kw = arguments(rhs[2:-1])
                if "offset" in kw or len(pos) > 2:
                    self.notes.add("presentation arguments removed, values at calculation bar")
                kind = OUTPUTS[name]
                if kind != "color":
                    keys = (
                        ["open", "high", "low", "close"]
                        if kind == "bars"
                        else ["condition" if kind == "alert" else "series"]
                    )
                    title = kw.get("title", pos[len(keys)] if len(pos) > len(keys) else [])
                    for j, key in enumerate(keys):
                        expr = kw.get(key, pos[j] if j < len(pos) else [])
                        label = title[0][1:-1] if len(title) == 1 and title[0][0] in "'\"" else ""
                        original = (
                            not nested
                            and name in ("plot", "plotshape", "plotchar")
                            and bool(self.reserved)
                        )
                        if original:
                            label = next(plot_names)
                        if kind == "bars":
                            label = f"{label}_{key}"
                        self.add(line, kind, expr, label, original)
                index = {"color": 0, "value": 2, "bars": 5}.get(kind)
                color = kw.get(
                    "color", pos[index] if index is not None and index < len(pos) else []
                )
                if color:
                    colors.append((line, color))
                continue
            if name == "alert":
                self.omitted.append((line, "unresolved dynamic alert"))
            if any(t in ("label.new", "box.new", "alert", "line.new") for t in tokens):
                self.notes.add("unmapped drawing or dynamic event")
            if lhs:
                if indent:
                    self.scoped.update(lhs)
                if name == "switch":
                    switch = line
                for target in lhs:
                    self.defs[target].append(line)
                self.code[line] = [tokens]
            elif any(t in OUTPUTS for t in tokens):
                self.omitted.append((line, "nested output"))
        seen = set()
        for line, expr in colors:
            aliases = set()
            while len(expr) == 1 and len(self.defs.get(expr[0], [])) == 1:
                if expr[0] in aliases:
                    break
                aliases.add(expr[0])
                decl = self.code[self.defs[expr[0]][0]][0]
                expr = decl[decl.index("=") + 1 :]
            try:
                for cond in color_predicates(expr):
                    if tuple(cond) not in seen:
                        self.add(line, "color", cond, "")
                        seen.add(tuple(cond))
            except Blocked as error:
                self.omitted.append((line, str(error)))
        if not self.outputs:
            raise Blocked("no explicit output")
        if len(self.outputs) > 128:
            # Numeric and explicit event outputs precede derived color predicates.
            for output in self.outputs[128:]:
                self.omitted.append((output.line, f"output limit: {output.name}"))
            self.outputs = self.outputs[:128]

    def add(self, line, kind, expr, label, original=False):
        if not expr:
            self.omitted.append((line, "empty expression"))
            return
        if not original and not label and len(expr) == 1 and IDENT.fullmatch(expr[0]):
            label = expr[0]
        if not original and (not label or label in self.labels or label in self.reserved):
            label = f"{kind}_{line}_{len(self.outputs)}"
            while label in self.reserved:
                label += "_"
        if label in self.labels:
            raise Blocked("duplicate output")
        self.labels.add(label)
        self.outputs.append(Output(line, label, kind, expr))

    def select(self, outputs):
        needed, todo, functions = set(), set(), {}
        for out in outputs:
            todo.update(symbols(out.tokens))
        while todo:
            key = todo.pop()
            if key in self.scoped:
                raise Blocked("scoped dependency")
            if key in self.functions and key not in functions:
                params, body, line = self.functions[key]
                if not body or len(set(params)) != len(params):
                    raise Blocked("unsupported local function")
                functions[key] = (params, body)
                todo.update(symbols(body) - set(params))
            for line in self.defs.get(key, ()):
                if line not in needed:
                    needed.add(line)
                    for ts in self.code[line]:
                        todo.update(symbols(ts))
        entries = [(n, " ".join(ts)) for n in sorted(needed) for ts in self.code[n]]
        entries.extend(
            (out.line, "plot ( " + " ".join(out.tokens) + " , " + json.dumps(out.name) + " )")
            for out in outputs
        )
        text = self.header + "\n".join(s for _, s in sorted(entries, key=lambda e: e[0]))
        return text, functions, sorted(needed)

    def plan(self, outputs, optimize=True):
        text, funcs, lines = self.select(outputs)
        result = compile_source(text, optimize, functions=funcs)
        result["lines"] = lines
        result["kinds"] = {out.name: out.kind for out in outputs}
        result["source_lines"] = {out.name: out.line for out in outputs}
        return result


def strategy_plan(source, optimize=True):
    """First try the combined graph, then retain independently compilable outputs."""
    graph = Slice(source)
    chosen = graph.outputs
    try:
        result = graph.plan(chosen, optimize)
    except Blocked:
        chosen = []
        for output in graph.outputs:
            try:
                result = graph.plan(chosen + [output], optimize)
            except Blocked as error:
                graph.omitted.append((output.line, str(error)))
            else:
                chosen.append(output)
        if not chosen:
            raise Blocked(graph.omitted[0][1])
    result.update(
        mode="partial" if graph.omitted else "extracted",
        omitted=graph.omitted,
        notes=sorted(graph.notes),
    )
    return result


def candidate(source, optimize=True, force=False):
    """Both CLI routes extract strategy signals. Keep force for existing callers."""
    return strategy_plan(source, optimize)
