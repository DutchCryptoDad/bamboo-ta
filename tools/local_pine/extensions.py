"""Static selections, tuple lowering and bounded single-variable feedback."""

import re

TUPLES = {"ta.bb": 3, "ta.macd": 4, "ta.kc": 3}
TYPES = {"string", "color", "int", "float", "bool"}


def lower_tuple(parser, tokens, error):
    if "]" not in tokens:
        raise error("invalid tuple")
    end = tokens.index("]")
    targets = tokens[1:end:2]
    if (
        len(targets) != 3
        or tokens[2:end:2] != [",", ","]
        or tokens[end + 1 : end + 2] != ["="]
        or end != 6
    ):
        raise error("unsupported tuple assignment")
    parser.tokens = tokens[end + 2 :]
    idx = parser.expr()
    op, name, args = parser.nodes[idx]
    if parser.tokens or op != "tuple":
        raise error("expected tuple function")
    src, n, k = args[:3]

    def call(op, *refs):
        return parser.node(op, None, *refs)

    def binary(op, a, b):
        return parser.node("binary", op, a, b)

    if name == "ta.macd":
        line = binary("-", call("ta.ema", src, n), call("ta.ema", src, k))
        signal = call("ta.ema", line, args[3])
        result = line, signal, binary("-", line, signal)
    else:
        if name == "ta.bb":
            basis = call("ta.sma", src, n)
            spread = call("ta.stdev", src, n)
        else:
            basis = call("ta.ema", src, n)
            spread = call("ta.ema", parser.names["ta.tr"], n)
        width = binary("*", spread, k)
        result = basis, binary("+", basis, width), binary("-", basis, width)
    for target, ref in zip(targets, result):
        if target == "_":
            continue
        if not re.fullmatch(r"[a-zA-Z_]\w*", target) or target in parser.names:
            raise error("invalid tuple target")
        parser.names[target] = ref


def lower_feedback(parser, idx, seed, error):
    """Extract the scalar path from the previous value to the new state."""
    dependent = {parser.previous, parser.names["@current"]}
    for i in range(parser.previous + 1, idx + 1):
        if dependent.intersection(parser.nodes[i][2]):
            dependent.add(i)
    if idx not in dependent:
        return idx
    external = [seed]
    steps = []
    slots = {}
    for i in sorted(dependent):
        op, value, refs = parser.nodes[i]
        if op not in {
            "previous",
            "current",
            "binary",
            "unary",
            "where",
            "nz",
            "na",
            "math.min",
            "math.max",
            "math.abs",
        }:
            raise error("unsupported feedback operation")
        args = []
        for j in refs:
            if j in dependent:
                args.append(slots[j])
            else:
                external.append(j)
                args.append(-len(external))
        slots[i] = len(steps)
        steps.append((op, value, tuple(args)))
    return parser.node("feedback", (slots[idx], tuple(steps)), *external)


def selections(statements, parser, error):
    """Select a fixed string switch. Require simple expression arms only."""
    pending = None
    selector = chosen = None
    for line, tokens in statements:
        if pending and tokens[:2] != ["=", ">"] and tokens[1:3] != ["=", ">"]:
            if chosen is None:
                raise error("unmatched switch")
            yield pending[0], pending[1] + chosen
            pending = None
        if pending:
            default = tokens[:2] == ["=", ">"]
            if not default and tokens[0][0] not in ("'", '"'):
                raise error("dynamic switch arm")
            arm = tokens[2 if default else 3 :]
            if not arm or "=" in arm:
                raise error("unsupported switch arm")
            if chosen is None and (default or tokens[0][1:-1] == selector):
                chosen = arm
        elif tokens[-2:-1] == ["switch"] and tokens[-3:-2] == ["="]:
            selector = parser.inputs.get(tokens[-1])
            if not isinstance(selector, str):
                raise error("dynamic switch selector")
            pending = (line, tokens[:-2])
            chosen = None
        else:
            yield line, tokens
    if pending:
        if chosen is None:
            raise error("unmatched switch")
        yield pending[0], pending[1] + chosen
