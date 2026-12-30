"""Parse expressions into a topologically ordered, closed instruction set."""

import json
import math
import re

from .archive import VERSION
from .extensions import TYPES, TUPLES, lower_tuple, lower_feedback, selections

TOKEN = re.compile(
    r"""\s+|//.*|#[a-fA-F0-9]{6,8}|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?|[A-Za-z_]\w*(?:\.\w+)*|==|!=|>=|<=|."""
)
POWER = {
    "?": 1,
    "or": 2,
    "and": 3,
    "==": 4,
    "!=": 4,
    ">": 5,
    "<": 5,
    ">=": 5,
    "<=": 5,
    "+": 6,
    "-": 6,
    "*": 7,
    "/": 7,
    "%": 7,
    "[": 9,
}
ARITY = {
    "ta." + op: (2, 2)
    for op in "sma ema rma wma stdev highest lowest crossover crossunder cross rsi".split()
}
ARITY.update(
    {
        "ta.linreg": (3, 3),
        "ta.change": (1, 2),
        "ta.atr": (1, 1),
        "ta.tr": (1, 1),
        "nz": (1, 2),
        "na": (1, 1),
    }
)
ARITY.update({"math." + k: (1, 1) for k in "abs sqrt log exp floor ceil".split()})
ARITY.update({"math." + k: (2, 16) for k in ("avg", "max", "min")})
PARAMETERS = {
    "ta.variance": ("source", "length", "biased"),
    "ta.percentile_nearest_rank": ("source", "length", "percentage"),
    "ta.percentile_linear_interpolation": ("source", "length", "percentage"),
    "ta.valuewhen": ("condition", "source", "occurrence"),
    "ta.barssince": ("condition",),
}
ARITY.update(
    {
        key: (2 if key == "ta.variance" else len(params), len(params))
        for key, params in PARAMETERS.items()
    }
)
LEGACY = {k.split(".")[1]: k for k in ARITY if "." in k}
FIELDS = "open high low close volume hl2 hlc3 ohlc4 ta.tr".split()
INPUTS = {
    "input",
    "input.int",
    "input.float",
    "input.bool",
    "input.source",
    "input.color",
    "input.session",
    "input.symbol",
    "input.timeframe",
    "input.string",
    "input.resolution",
}
PLOTS = {"plot", "plotshape", "plotchar"}


class Blocked(ValueError):
    """No executable candidate can be emitted."""


def statements(source):
    pending = []
    level = 0
    for line, text in enumerate(source.splitlines(), 1):
        tokens = [t for t in TOKEN.findall(text) if not t.isspace() and not t.startswith("//")]
        if not tokens:
            continue
        if not pending:
            start = line
        pending.extend(tokens)
        level += tokens.count("(") - tokens.count(")")
        if level < 0 or len(pending) > 400:
            raise Blocked("statement limit or unbalanced parentheses")
        if not level and pending[-1] not in ("?", ":"):
            yield start, pending
            pending = []
    if pending:
        raise Blocked("unclosed statement")


class Parser:
    def __init__(self, version, optimize, functions=None):
        self.strategy = functions is not None
        self.functions = functions or {}
        self.active = set()
        self.expansions = 0
        self.version = version
        self.optimize = optimize
        self.nodes = []
        self.cache = {}
        self.names = {name: self.node("field", name) for name in FIELDS}
        self.inputs = {}
        self.outputs = {}
        self.ignored = []
        self.persistent = {}
        self.updated = set()
        self.history = set()
        self.read_persistent = set()
        self.previous = None

    def node(self, op, value, *args):
        key = (op, type(value), value, *args)
        if self.optimize and key in self.cache:
            return self.cache[key]
        i = len(self.nodes)
        self.nodes.append((op, value, list(args)))
        self.cache[key] = i
        return i

    def pop(self, expected=None):
        if not self.tokens or expected and self.tokens[0] != expected:
            raise Blocked("unexpected syntax")
        return self.tokens.pop(0)

    def options(self):
        self.pop("[")
        while self.tokens and self.tokens[0] != "]":
            option = self.expr()
            if self.nodes[option][0] not in ("literal", "display"):
                raise Blocked("dynamic input options")
            if self.tokens[:1] != [","]:
                break
            self.pop()
        self.pop("]")
        return self.node("display", "options")

    def call(self, name):
        self.pop("(")
        args, kwargs = [], {}
        while self.tokens and self.tokens[0] != ")":
            if self.tokens[1:2] == ["="]:
                key = self.pop()
                self.pop("=")
                if key in kwargs:
                    raise Blocked("duplicate argument")
                if key == "options" and name in INPUTS:
                    kwargs[key] = self.options()
                else:
                    kwargs[key] = self.expr()
            else:
                if kwargs:
                    raise Blocked("positional after keyword")
                if name in INPUTS and self.tokens[0] == "[" and len(args) == 2:
                    args.append(self.options())
                else:
                    args.append(self.expr())
            if self.tokens[:1] != [","]:
                break
            self.pop()
        self.pop(")")
        if name in self.functions:
            params, body = self.functions[name]
            self.expansions += 1
            if name in self.active or self.expansions > 128 or kwargs or len(params) != len(args):
                raise Blocked("recursive or unsupported local call")
            outer = self.names, self.tokens
            self.active.add(name)
            self.names = dict(self.names, **dict(zip(params, args)))
            self.tokens = body.copy()
            try:
                result = self.expr()
                if self.tokens:
                    raise Blocked("unsupported function body")
                return result
            finally:
                self.active.remove(name)
                self.names, self.tokens = outer
        if self.strategy:
            full = "ta." + name if self.version <= 4 and "." not in name else name
            lengths = {
                "ta.stoch": 4,
                "ta.vwma": 2,
                "ta.roc": 2,
                "ta.mom": 2,
                "ta.hma": 2,
                "ta.percentrank": 2,
                "ta.pivothigh": 3,
                "ta.pivotlow": 3,
            }
            if full in lengths and not kwargs:
                if full in ("ta.pivothigh", "ta.pivotlow") and len(args) == 2:
                    args.insert(0, self.names["high" if full == "ta.pivothigh" else "low"])
                if len(args) == lengths[full]:
                    return self.node(full, None, *args)
            if full in ("ta.highest", "ta.lowest") and len(args) == 1 and not kwargs:
                return self.node(
                    full, None, self.names["high" if full == "ta.highest" else "low"], *args
                )
        if name in ("request.security", "security"):
            if len(args) != 3 or kwargs:
                raise Blocked("unsupported security options")
            symbol, period, expression = args
            if self.nodes[symbol][:2] != ("context", "syminfo.tickerid") or self.nodes[period][
                :2
            ] not in (("context", "timeframe.period"), ("literal", "")):
                raise Blocked("different symbol or timeframe")
            return expression
        if name in ("color.new", "color.rgb", "color.from_gradient"):
            return self.node("display", name)
        if name in INPUTS | PLOTS | {
            "study",
            "indicator",
            "fill",
            "alertcondition",
            "hline",
            "barcolor",
            "bgcolor",
        }:
            return self.node("special", (name, tuple(kwargs)), *args, *kwargs.values())
        if self.version <= 4:
            name = LEGACY.get(name, name)
        if self.version <= 4 and "ta." + name in TUPLES:
            name = "ta." + name
        if name in PARAMETERS and kwargs:
            params = PARAMETERS[name]
            if not set(kwargs) <= set(params[len(args) :]):
                raise Blocked("unknown or repeated argument")
            for key in params[len(args) :]:
                if key not in kwargs:
                    break
                args.append(kwargs.pop(key))
        if name in TUPLES and not kwargs and len(args) == TUPLES[name]:
            return self.node("tuple", name, *args)
        if name not in ARITY or kwargs or not ARITY[name][0] <= len(args) <= ARITY[name][1]:
            raise Blocked("unsupported call " + name[:48])
        return self.node(name, None, *args)

    def expr(self, minimum=0):
        t = self.pop()
        if t in ("-", "+", "not"):
            operand = self.expr(8)
            kind, val, _ = self.nodes[operand]
            if t in ("+", "-") and kind == "literal" and type(val) in (float, int):
                i = self.node("literal", -val if t == "-" else val)
            else:
                i = self.node("unary", t, operand)
        elif t == "(":
            i = self.expr()
            self.pop(")")
        elif t[0] in ("'", '"'):
            i = self.node("literal", json.loads(t) if t[0] == '"' else t[1:-1])
        elif t[0].isdigit() or t.startswith("."):
            num = float(t) if any(c in t for c in ".eE") else int(t)
            if not math.isfinite(num) or abs(num) > 1e15:
                raise Blocked("literal limit")
            i = self.node("literal", num)
        elif self.tokens[:1] == ["("]:
            i = self.call(t)
        elif t in ("true", "false", "na"):
            i = self.node("literal", {"true": True, "false": False, "na": None}[t])
        elif t.startswith(
            (
                "#",
                "hline.",
                "display.",
                "scale.",
                "format.",
                "color.",
                "plot.",
                "shape.",
                "location.",
                "size.",
                "input.",
            )
        ):
            i = self.node("display", t)
        elif t == "tr" and self.version <= 4:
            i = self.names["ta.tr"]
        elif t in ("syminfo.tickerid", "timeframe.period"):
            i = self.node("context", t)
        elif t in self.names:
            if t in self.persistent:
                self.read_persistent.add(t)
            i = self.names[t]
        else:
            raise Blocked("unknown symbol " + t[:48])
        while self.tokens and POWER.get(self.tokens[0], -1) >= minimum:
            op = self.pop()
            if op == "[":
                n = self.pop()
                if self.strategy and n in self.names:
                    kind, val, _ = self.nodes[self.names[n]]
                    if kind == "literal" and type(val) is int:
                        n = str(val)
                if not n.isdecimal() or len(n) > 5:
                    raise Blocked("unsafe history")
                self.pop("]")
                self.history.add(t)
                i = self.node("shift", int(n), i)
            elif op == "?":
                yes = self.expr()
                self.pop(":")
                no = self.expr(1)
                kind, flag, _ = self.nodes[i]
                if kind == "literal" and isinstance(flag, bool):
                    i = yes if flag else no
                else:
                    i = self.node("where", None, i, yes, no)
            else:
                right = self.expr(POWER[op] + 1)
                a, b = self.nodes[i], self.nodes[right]
                if (
                    op in ("==", "!=")
                    and a[0] == b[0] == "literal"
                    and isinstance(a[1], str)
                    and isinstance(b[1], str)
                ):
                    i = self.node("literal", (a[1] == b[1]) == (op == "=="))
                else:
                    i = self.node("binary", op, i, right)
        return i

    def statement(self, line, tokens):
        if tokens[0] == "const" and len(tokens) >= 5 and tokens[1] in TYPES:
            tokens = tokens[1:]
        if tokens[0] == "[":
            return lower_tuple(self, tokens, Blocked)
        persistent = tokens[0] == "var"
        if persistent:
            tokens = tokens[1:]
        if tokens and tokens[0] in TYPES and tokens[2:3] == ["="]:
            tokens = tokens[1:]
        if not tokens:
            raise Blocked("empty declaration")
        if tokens[1:3] == [":", "="]:
            return self.reassign(tokens[0], tokens[3:])
        if persistent and tokens[1:2] != ["="]:
            raise Blocked("invalid persistent declaration")
        self.tokens = tokens
        target = None
        if tokens[1:2] == ["="]:
            target = self.pop()
            self.pop("=")
            if not re.fullmatch(r"[a-zA-Z_]\w*", target) or target in self.names:
                raise Blocked("invalid or repeated assignment")
        idx = self.expr()
        if self.tokens:
            if self.tokens[:2] == [":", "="]:
                raise Blocked("state reassignment")
            raise Blocked("trailing syntax")
        op, value, refs = self.nodes[idx]
        if op == "special":
            name, keys = value
            args = refs[: len(refs) - len(keys)]
            kw = dict(zip(keys, refs[len(args) :]))
            if name in INPUTS and target:
                default = kw.get("defval", args[0] if args else None)
                if default is None or self.nodes[default][0] not in ("literal", "field", "display"):
                    raise Blocked("dynamic input")
                self.inputs[target] = self.nodes[default][1]
                idx = default
            elif name in PLOTS:
                series = kw.get("series", args[0] if args else None)
                offset = self.nodes[kw["offset"]] if "offset" in kw else ("literal", 0)
                if (
                    series is None
                    or offset[:2] != ("literal", 0)
                    or len(args) > (3 if name == "plot" else 2)
                    or "show_last" in kw
                ):
                    raise Blocked("plot position or arguments")
                title = kw.get("title", args[1] if len(args) > 1 else None)
                label = self.nodes[title][1] if title is not None else f"plot_{line}"
                if isinstance(label, str) and label in self.outputs:
                    label = f"{label} (line {line})"
                if not isinstance(label, str) or label in self.outputs:
                    raise Blocked("ambiguous plot")
                self.outputs[label] = series
            elif name in ("study", "indicator"):
                if len(args) > 3 or any(
                    self.nodes[kw[k]][1] != "" for k in ("timeframe", "resolution") if k in kw
                ):
                    raise Blocked("study timeframe")
            elif name in ("fill", "alertcondition", "barcolor", "bgcolor", "hline"):
                self.ignored.append(line)
            else:
                raise Blocked("unsupported input")
        elif not target:
            raise Blocked("unbound expression")
        if target:
            if persistent:
                if self.nodes[idx][0] not in ("literal", "field", "display"):
                    raise Blocked("unsupported var initializer")
                self.persistent[target] = idx
                if self.nodes[idx][0] == "field":
                    idx = self.node("first", None, idx)
            self.names[target] = idx

    def reassign(self, target, rhs):
        if (
            target not in self.names
            or target in FIELDS
            or target in self.inputs
            or target in self.updated
            or target in self.history
            or target in self.read_persistent
        ):
            raise Blocked("unsupported state reassignment")
        seed = self.names[target]
        self.previous = self.node("previous", target)
        self.tokens = []
        while rhs:
            t = rhs.pop(0)
            if t == target and rhs[:1] == ["["]:
                if rhs[:3] != ["[", "1", "]"]:
                    raise Blocked("unsupported feedback history")
                del rhs[:3]
                t = "@previous"
            elif t == target and target in self.persistent:
                t = "@current"
            self.tokens.append(t)
        self.names["@previous"] = self.previous
        self.names["@current"] = self.node("current", target)
        idx = self.expr()
        if self.tokens:
            raise Blocked("trailing state syntax")
        self.names[target] = lower_feedback(self, idx, seed, Blocked)
        self.updated.add(target)
        del self.names["@previous"], self.names["@current"]

    def finish(self):
        if not self.outputs:
            raise Blocked("no numeric plot candidate")
        needed = set(self.outputs.values())
        for i in reversed(range(len(self.nodes))):
            if i in needed:
                op, value, refs = self.nodes[i]
                if (
                    op in ("context", "display", "special", "previous", "current", "tuple")
                    or isinstance(value, str)
                    and op == "literal"
                ):
                    raise Blocked("non-numeric dependency")
                needed.update(refs)
        remap = {old: new for new, old in enumerate(sorted(needed))}
        nodes = [
            (op, value, [remap[j] for j in refs])
            for i, (op, value, refs) in enumerate(self.nodes)
            if i in needed
        ]
        return dict(
            version=self.version,
            nodes=nodes,
            inputs=self.inputs,
            outputs={k: remap[v] for k, v in self.outputs.items()},
            ignored_lines=self.ignored,
        )


def compile_source(source, optimize=True, *, functions=None):
    if len(source) > 100_000:
        raise Blocked("source size")
    versions = VERSION.findall(source)
    if len(versions) != 1 or versions[0] not in list("123456"):
        raise Blocked("missing or unsupported version")
    parser = Parser(int(versions[0]), optimize, functions)
    line = 0
    try:
        for line, tokens in selections(statements(source), parser, Blocked):
            parser.statement(line, tokens)
        return parser.finish()
    except (ValueError, SyntaxError, RecursionError, OverflowError) as error:
        raise Blocked(f"line {line}: {error}") from error
