"""Estimates Big O by reading the code (it never runs it).

This is a set of rules for common patterns, not a proof. Every input size is
called n, so a loop over m rows and n columns is reported as n * n.
"""
import ast
from typing import NamedTuple


class Cost(NamedTuple):
    exp: int = 0  # 0 = none, 1 = 2^n, 2 = n!
    pow: float = 0
    log: int = 0
    why: tuple = ()

    @property
    def key(self):
        return (self.exp, self.pow, self.log)

    def times(self, other):
        why = self.why + tuple(w for w in other.why if w not in self.why)
        return Cost(max(self.exp, other.exp), self.pow + other.pow, self.log + other.log, why)

    def because(self, text, node):
        return self._replace(why=(f"{text} (line {node.lineno})",))

    def __str__(self):
        parts = []
        if self.pow == 0.5:
            parts.append("√n")
        elif self.pow:
            power = f"{self.pow:g}".translate(str.maketrans("0123456789.", "⁰¹²³⁴⁵⁶⁷⁸⁹·"))
            parts.append("n" if self.pow == 1 else "n" + power)
        if self.log:
            parts.append("log n" if self.log == 1 else f"log{'⁰¹²³⁴⁵⁶⁷⁸⁹'[min(self.log, 9)]} n")
        if self.exp:
            parts.append("2ⁿ" if self.exp == 1 else "n!")
        return f"O({' · '.join(parts) if self.exp else ' '.join(parts)})" if parts else "O(1)"


ONE, SQRT, N = Cost(), Cost(pow=0.5), Cost(pow=1)
LOG, NLOGN = Cost(log=1), Cost(pow=1, log=1)
EXP, FACT = Cost(exp=1), Cost(exp=2)

LOOPS = (ast.For, ast.While)
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)
GROW = {"append", "appendleft", "add", "extend", "insert", "update", "setdefault"}
SHRINK = {"pop", "popleft", "remove", "discard", "popitem"}
BUILDERS = {"list": "list", "sorted": "list", "set": "set", "frozenset": "set", "dict": "dict", "tuple": "list",
            "Counter": "dict", "defaultdict": "dict", "OrderedDict": "dict", "deque": "list", "str": "str"}
ANNOTATIONS = {"list": "list", "List": "list", "str": "str", "set": "set", "Set": "set", "dict": "dict",
               "Dict": "dict", "Tuple": "list", "tuple": "list"}
LINEAR_CALLS = {"sum", "min", "max", "any", "all", "heapify", "accumulate", "deepcopy", "reduce"}
LINEAR_METHODS = {"count", "index", "find", "replace", "split", "join", "reverse", "copy", "insert", "extend",
                  "update", "lower", "upper", "strip", "rfind", "startswith", "endswith"}
PASS_THROUGH = {"enumerate", "reversed", "list", "sorted", "set", "tuple", "iter", "map", "filter", "Counter"}
TREE_LINKS = {"left", "right", "next", "children", "child", "neighbors"}


def biggest(*costs):
    return max(costs, key=lambda c: c.key, default=ONE)


def walk(nodes):
    """Every node inside `nodes`, without entering nested functions."""
    todo = list(nodes) if isinstance(nodes, (list, tuple)) else [nodes]
    while todo:
        node = todo.pop(0)
        yield node
        todo[:0] = [c for c in ast.iter_child_nodes(node) if not isinstance(c, FUNCS + (ast.Lambda, ast.ClassDef))]


def name_of(node):
    """`x` -> 'x', `self.x` -> 'self.x', `x[i]` -> 'x'."""
    while isinstance(node, ast.Subscript):
        node = node.value
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
        return f"self.{node.attr}"
    return None


def names_in(node):
    return {name_of(n) for n in ast.walk(node)} - {None}


def called(node):
    func = node.func
    return func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""


def is_method(node):
    return isinstance(node.func, ast.Attribute) and not (
        isinstance(node.func.value, ast.Name) and node.func.value.id in {"heapq", "math", "collections", "itertools", "functools", "bisect", "copy"})


def assignments(nodes):
    """(name, value, node) for each plain `name = value`, unpacking tuples."""
    for node in walk(nodes):
        targets, value = [], None
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)) and node.value:
            targets, value = [node.target], node.value
        for target in targets:
            if isinstance(target, ast.Tuple):
                same = isinstance(value, ast.Tuple) and len(value.elts) == len(target.elts)
                pairs = zip(target.elts, value.elts if same else [value] * len(target.elts))
            else:
                pairs = [(target, value)]
            for item, item_value in pairs:
                if name_of(item) and not isinstance(item, ast.Subscript):
                    yield name_of(item), item_value, node


def shrunk(nodes):
    """Names that have items taken out of them."""
    found = set()
    for node in walk(nodes):
        if isinstance(node, ast.Call):
            if is_method(node) and called(node) in SHRINK:
                found.add(name_of(node.func.value))
            elif called(node) in {"heappop", "heapreplace"} and node.args:
                found.add(name_of(node.args[0]))
        elif isinstance(node, ast.Delete):
            found |= {name_of(t) for t in node.targets}
    return found - {None}


def grown(nodes):
    found = set()
    for node in walk(nodes):
        if isinstance(node, ast.Call):
            if is_method(node) and called(node) in GROW:
                found.add(name_of(node.func.value))
            elif called(node) == "heappush" and node.args:
                found.add(name_of(node.args[0]))
        elif isinstance(node, ast.AugAssign):
            found.add(name_of(node.target))
    return found - {None}


def is_halving(node):
    """Does this expression contain `// 2`, `/ 2` or `>> 1`?"""
    return any(isinstance(n, ast.BinOp) and isinstance(n.op, (ast.FloorDiv, ast.Div, ast.RShift))
               and isinstance(n.right, ast.Constant) for n in ast.walk(node))


def marks_visited(nodes):
    """Names used to skip work that is already done: visited sets, memo tables, marked grids."""
    nodes = nodes if isinstance(nodes, list) else [nodes]
    tested, returned, stored, writes = set(), set(), set(), {}
    for node in walk(nodes):
        if isinstance(node, (ast.If, ast.IfExp)):
            for test in ast.walk(node.test):
                if isinstance(test, ast.Compare) and isinstance(test.ops[0], (ast.In, ast.NotIn)):
                    tested.add(name_of(test.comparators[0]))
                elif isinstance(test, ast.Subscript):
                    tested.add(name_of(test))
        elif isinstance(node, ast.Return) and isinstance(node.value, ast.Subscript):
            returned.add(name_of(node.value))
        elif isinstance(node, ast.Call) and is_method(node) and called(node) == "add":
            stored.add(name_of(node.func.value))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Subscript):
                    writes[name_of(target)] = writes.get(name_of(target), 0) + 1
    # Written twice usually means "mark, explore, unmark", which is backtracking.
    stored |= {name for name, count in writes.items() if count == 1 or name in returned}
    return (tested & stored) - shrunk(nodes) - {None}


class Function:
    def __init__(self, node, owner=None, parent=None):
        self.node, self.owner, self.parent = node, owner, parent
        self.name = node.name
        self.params = [a.arg for a in node.args.args if a.arg not in ("self", "cls")]
        self.nested = {}
        self.markers = set()  # not empty: total work is shared by all calls
        self.kinds, self.fixed = {}, set()


class Analyzer:
    def __init__(self, tree):
        self.tree = tree
        self.module, self.methods = {}, {}
        self.results = {}
        self.top = []
        for node in tree.body:
            if isinstance(node, FUNCS):
                self.module[node.name] = self.collect(node)
                self.top.append(self.module[node.name])
            elif isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, FUNCS):
                        fn = self.collect(item, node.name)
                        self.methods[node.name, item.name] = fn
                        self.top.append(fn)
        self.script = not self.top
        root = ast.parse("def main(): pass").body[0]
        root.body = [n for n in tree.body if not isinstance(n, FUNCS + (ast.ClassDef,))] or root.body
        self.root = Function(root)
        self.learn(self.root)
        for fn in self.top:
            if fn.name == "__init__":
                self.learn(fn)
        for fn in self.top:
            self.learn(fn)

    def collect(self, node, owner=None, parent=None):
        fn = Function(node, owner, parent)
        for item in ast.walk(node):
            for child in ast.iter_child_nodes(item):
                if isinstance(child, FUNCS) and self.closest(node, child):
                    fn.nested[child.name] = self.collect(child, owner, fn)
        return fn

    @staticmethod
    def closest(outer, inner):
        return any(inner in ast.iter_child_nodes(n) for n in walk(outer))

    # --- What each name holds -------------------------------------------------

    def learn(self, fn):
        for arg in fn.node.args.args:
            note = arg.annotation
            if isinstance(note, ast.Subscript):
                note = note.value
            if isinstance(note, ast.Name) and note.id in ANNOTATIONS:
                fn.kinds[arg.arg] = ANNOTATIONS[note.id]
        changed = grown(list(ast.walk(fn.node)))
        values = {}
        for name, value, _ in assignments(fn.node.body):
            values.setdefault(name, []).append(value)
        for name, options in values.items():
            kind = next((k for k in (self.kind(v, fn) for v in options) if k), None)
            if kind:
                fn.kinds.setdefault(name, kind)
            if name not in changed and name not in fn.params and all(self.is_fixed(v, fn) for v in options):
                if not (self.script and kind):
                    fn.fixed.add(name)
        for child in fn.nested.values():
            self.learn(child)

    def lookup(self, name, fn):
        while fn:
            if name in fn.kinds or name in fn.fixed or name in fn.params:
                return fn
            fn = fn.parent
        if name.startswith("self."):
            for method in self.top:
                if name in method.kinds:
                    return method
        return self.root if name in self.root.kinds or name in self.root.fixed else None

    def kind(self, node, fn):
        if isinstance(node, (ast.Name, ast.Attribute)):
            name = name_of(node)
            home = name and self.lookup(name, fn)
            return home.kinds.get(name) if home else None
        if isinstance(node, (ast.List, ast.ListComp, ast.Tuple)):
            return "list"
        if isinstance(node, (ast.Set, ast.SetComp)):
            return "set"
        if isinstance(node, (ast.Dict, ast.DictComp)):
            return "dict"
        if isinstance(node, ast.JoinedStr) or isinstance(node, ast.Constant) and isinstance(node.value, str):
            return "str"
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult)):
            return self.kind(node.left, fn) or self.kind(node.right, fn)
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
            return self.kind(node.value, fn)
        if isinstance(node, ast.Call):
            if called(node) in {"lower", "upper", "strip", "join", "replace"}:
                return "str"
            if called(node) == "split":
                return "list"
            return BUILDERS.get(called(node))
        return None

    def is_fixed(self, node, fn):
        """True when the size does not depend on the input."""
        if node is None or isinstance(node, ast.Constant):
            return True
        if isinstance(node, ast.Name):
            home = self.lookup(node.id, fn)
            return bool(home and node.id in home.fixed)
        if isinstance(node, ast.Attribute):
            return node.attr.startswith("ascii_") or node.attr in {"digits", "inf"} or name_of(node) in (
                (self.lookup(name_of(node) or "", fn) or self.root).fixed)
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return bool(node.elts) and all(self.is_fixed(e, fn) or not self.kind(e, fn) for e in node.elts)
        if isinstance(node, ast.Dict):
            return bool(node.keys)
        if isinstance(node, ast.UnaryOp):
            return self.is_fixed(node.operand, fn)
        if isinstance(node, ast.BinOp):
            return self.is_fixed(node.left, fn) and self.is_fixed(node.right, fn)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return all(self.repeats(g.iter, fn, []).key == ONE.key for g in node.generators)
        if isinstance(node, ast.Call):
            if called(node) in {"float", "int", "ord"}:
                return all(self.is_fixed(a, fn) for a in node.args)
            if called(node) in {"len", "range", *PASS_THROUGH} and node.args:
                return all(self.is_fixed(a, fn) for a in node.args)
        return False

    # --- Loops ----------------------------------------------------------------

    def repeats(self, node, fn, loops):
        """How many times does `for ... in node` go round?"""
        if any(isinstance(n, ast.Call) and called(n) in {"sqrt", "isqrt"} or isinstance(n, ast.BinOp)
               and isinstance(n.op, ast.Pow) and isinstance(n.right, ast.Constant) and n.right.value == 0.5
               for n in ast.walk(node)):
            return SQRT
        if isinstance(node, ast.Call):
            name = called(node)
            if name == "range":
                args = node.args
                if all(self.is_fixed(a, fn) for a in args):
                    return ONE
                if len(args) >= 2 and isinstance(args[1], ast.BinOp) and self.is_fixed(args[1].right, fn) \
                        and ast.dump(args[1].left) == ast.dump(args[0]):
                    return ONE  # range(i, i + 3)
                outer = {name_of(loop.target) for loop in loops if isinstance(loop, ast.For)}
                if len(args) == 3 and name_of(args[2]) in outer - {None}:
                    return LOG  # n/1 + n/2 + n/3 + ... = n log n in total
                return N
            if name in {"items", "keys", "values"} and is_method(node):
                return self.repeats(node.func.value, fn, loops)
            if name == "zip":
                return min((self.repeats(a, fn, loops) for a in node.args), key=lambda c: c.key, default=ONE)
            if name in PASS_THROUGH and node.args:
                return self.repeats(node.args[-1], fn, loops)
            if name == "permutations":
                return FACT
            if name in {"combinations", "product", "combinations_with_replacement"}:
                return EXP
        return ONE if self.is_fixed(node, fn) else N

    def for_cost(self, node, fn, loops):
        cost = self.repeats(node.iter, fn, loops)
        if cost.key == ONE.key:
            return ONE
        # Visiting each node's neighbours adds up to all edges, not n for every node.
        spread = isinstance(node.iter, ast.Subscript) and not isinstance(node.iter.slice, ast.Slice) \
            or isinstance(node.iter, ast.Attribute) and node.iter.attr in TREE_LINKS \
            or isinstance(node.iter, ast.Call) and called(node.iter) == "get"
        queues = [loop for loop in loops if isinstance(loop, ast.While) and names_in(loop.test) & shrunk(loop.body)]
        if spread and (queues or fn.markers):
            return ONE
        if queues and isinstance(node.iter, ast.Call) and called(node.iter) == "range":
            sizes = {name_of(c.args[0]) for c in ast.walk(node.iter) if isinstance(c, ast.Call) and called(c) == "len"}
            aliases = {name for name, value, _ in assignments(queues[-1].body)
                       if isinstance(value, ast.Call) and called(value) == "len"
                       and name_of(value.args[0]) in names_in(queues[-1].test)}
            if sizes & names_in(queues[-1].test) or aliases & names_in(node.iter):
                return ONE  # one level of a BFS
        return cost.because("loop", node)

    def while_cost(self, node, fn, loops):
        in_test = names_in(node.test)
        halved, moved = set(), set()
        for name, value, _ in assignments(node.body):
            if is_halving(value):
                halved.add(name)
        for item in walk(node.body):
            if isinstance(item, ast.AugAssign):
                moved.add(name_of(item.target))
                if isinstance(item.op, (ast.FloorDiv, ast.RShift, ast.Mult, ast.LShift, ast.Div)) \
                        and isinstance(item.value, ast.Constant) and name_of(item.target) in in_test:
                    return LOG.because("halving loop", node)
        for name, value, _ in assignments(node.body):
            endless = isinstance(node.test, ast.Constant)
            if (name in in_test or endless) and (names_in(value) & halved or name in halved and name in names_in(value)):
                return LOG.because("halving loop", node)
        moved |= shrunk(node.body)
        moved |= {n for n, v, _ in assignments(node.body) if isinstance(v, ast.Attribute) and name_of(v.value) == n}

        if any(isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Mult, ast.Pow)) and names_in(n.left) & moved
               for n in ast.walk(node.test)):
            return SQRT.because("loop up to √n", node)

        if loops:
            parent = loops[-1]
            inside = set(map(id, ast.walk(node)))
            reset = {n for n, _, where in assignments(parent.body) if id(where) not in inside}
            if isinstance(parent, ast.For):
                reset |= names_in(parent.target)
            used = in_test & moved
            if not used:
                used = moved & {n for s in walk(node.body) if isinstance(s, ast.Subscript) for n in names_in(s.slice)}
            if used and not used & reset:
                return ONE  # sliding window or stack: n steps in total, not n per round
            shared = marks_visited(node.body)
            if used and shared and not any(shared & {n for n, _, _ in assignments(p.body)} for p in loops):
                return ONE  # BFS from many starts, each cell visited once
            if isinstance(node.test, ast.Compare) and self.starts_run(node, parent):
                return ONE
        return N.because("loop", node)

    @staticmethod
    def starts_run(node, parent):
        """`if x - 1 not in seen: while x + 1 in seen` only walks each run once."""
        return any(isinstance(n, ast.If) and isinstance(n.test, ast.Compare) and isinstance(n.test.left, ast.BinOp)
                   and isinstance(n.test.left.op, ast.Sub) and isinstance(n.test.ops[0], ast.NotIn)
                   and isinstance(node.test.ops[0], ast.In)
                   and name_of(n.test.comparators[0]) == name_of(node.test.comparators[0])
                   and node in ast.walk(n) for n in walk(parent.body))

    # --- Functions ------------------------------------------------------------

    def find(self, call, fn):
        name = called(call)
        if isinstance(call.func, ast.Name):
            while fn:
                if name in fn.nested:
                    return fn.nested[name]
                if fn.name == name and not fn.owner:
                    return fn
                fn = fn.parent
            return self.module.get(name)
        if isinstance(call.func, ast.Attribute):
            if name_of(call.func.value) == "self":
                return self.methods.get((fn.owner, name))
            if not self.kind(call.func.value, fn):
                return next((f for (_, method), f in self.methods.items() if method == name), None)
        return None

    def analyze(self, fn):
        """(time, space) of one call."""
        if fn in self.results:
            return self.results[fn]
        self.results[fn] = (ONE, ONE)  # stops endless recursion while we are working on it
        self_calls = [n for n in walk(fn.node.body) if isinstance(n, ast.Call) and self.find(n, fn) is fn]
        cached = any(name in ast.dump(d) for d in fn.node.decorator_list for name in ("'cache'", "'lru_cache'"))
        if self_calls:
            fn.markers = marks_visited(fn.node.body) | ({"@cache"} if cached else set())
        scan = Scan(self, fn)
        body = biggest(scan.block(fn.node.body, []), *scan.shared)
        time, space = body, scan.space
        if self_calls:
            time, depth = self.recursion(fn, self_calls, body)
            space = biggest(space, depth)
        self.results[fn] = (time, space)
        return self.results[fn]

    def recursion(self, fn, calls, body):
        line = calls[0]
        args = [a for c in calls for a in c.args + [k.value for k in c.keywords]]
        if fn.markers:
            moving = {i for c in calls for i, a in enumerate(c.args[:len(fn.params)]) if name_of(a) != fn.params[i]
                      or isinstance(a, ast.Subscript)}
            states = Cost(pow=max(1, len(moving))).because("recursion, each state once", line)
            return states.times(body), states
        if any(isinstance(a, ast.Attribute) and a.attr in TREE_LINKS for a in args) or any(
                isinstance(n, ast.For) and isinstance(n.iter, ast.Attribute) and n.iter.attr in TREE_LINKS
                for n in walk(fn.node.body)):
            nodes = N.because("recursion, each node once", line)
            return nodes.times(body), N.because("recursion depth", line)

        halves = {n for n, v, _ in assignments(fn.node.body) if is_halving(v)}
        for _ in range(2):  # mid = ...; left = nums[:mid]; self.sort(left)
            halves |= {n for n, v, _ in assignments(fn.node.body) if names_in(v) & halves}
        count = self.calls_per_path(fn.node.body, calls)
        looped = any(c in ast.walk(loop) for loop in walk(fn.node.body)
                     if isinstance(loop, LOOPS + (ast.ListComp, ast.GeneratorExp)) for c in calls)
        if not looped and all(any(is_halving(a) or names_in(a) & halves for a in c.args) for c in calls):
            depth = LOG.because("recursion depth", line)
            if count >= 2:
                split = LOG if body.key == N.key else ONE
                time = body.times(split.because("splitting in half", line)) if body.pow >= 1 \
                    else N.because("recursion, splitting in half", line)
                return time, depth
            return (body if body.pow else LOG.because("recursion, halving", line).times(body)), depth
        depth = N.because("recursion depth", line)
        if looped:
            picks_unused = any(isinstance(n, ast.If) and any(
                isinstance(t, ast.Compare) and isinstance(t.ops[0], (ast.In, ast.NotIn)) or isinstance(t, ast.Subscript)
                and isinstance(n.test, (ast.Subscript, ast.UnaryOp)) for t in ast.walk(n.test))
                for n in walk(fn.node.body))
            removes_item = any(isinstance(a, ast.BinOp) and isinstance(a.left, ast.Subscript)
                               and isinstance(a.right, ast.Subscript) for a in args)
            swaps = any(isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple)
                        and isinstance(n.targets[0].elts[0], ast.Subscript) for n in walk(fn.node.body))
            from_start = any(isinstance(n, ast.For) and isinstance(n.iter, ast.Call) and called(n.iter) == "range"
                             and len(n.iter.args) > 1 and name_of(n.iter.args[0]) in fn.params
                             for n in walk(fn.node.body))
            if swaps or removes_item or picks_unused and not from_start:
                return FACT.because("tries every order", line).times(N), depth
            return EXP.because("tries every combination", line).times(N), depth
        if count >= 2:
            extra = body if body.pow else ONE
            return EXP.because(f"{count} recursive calls each time", line).times(extra), depth
        return N.because("recursion", line).times(body), depth

    def calls_per_path(self, body, calls):
        """The most recursive calls one run through `body` can make."""
        total = 0
        for i, node in enumerate(body):
            if isinstance(node, ast.If):
                total += sum(n in calls for n in ast.walk(node.test))
                rest = self.calls_per_path(body[i + 1:], calls)
                yes = self.calls_per_path(node.body, calls)
                no = self.calls_per_path(node.orelse, calls)
                leaves = isinstance(node.body[-1], (ast.Return, ast.Raise))
                return total + max(yes if leaves else yes + rest, no + rest)
            total += sum(n in calls for n in walk(node))
        return total

    def report(self):
        inner = {self.find(n, fn) for fn in self.top for n in ast.walk(fn.node) if isinstance(n, ast.Call)}
        shown = [f for f in self.top if f not in inner and f.name != "__init__"] or self.top
        if self.script:
            shown = [self.root]
        rows = []
        for fn in shown:
            time, space = self.analyze(fn)
            rows.append({
                "name": "Your code" if self.script else fn.name,
                "time": str(time), "timeWhy": " × ".join(time.why) or "no loops that grow with the input",
                "space": str(space), "spaceWhy": " × ".join(space.why) or "no storage that grows with the input",
            })
        return rows


class Scan:
    """Adds up the cost of one function body."""

    def __init__(self, analyzer, fn):
        self.a, self.fn = analyzer, fn
        self.space = ONE
        self.shared = []  # work done once in total, however often it is called
        self.factors = {}

    def uses(self, cost):
        self.space = biggest(self.space, cost)

    def block(self, body, loops):
        return biggest(ONE, *(self.statement(node, loops) for node in body))

    def statement(self, node, loops):
        if isinstance(node, FUNCS + (ast.ClassDef,)):
            return ONE
        if isinstance(node, LOOPS):
            is_for = isinstance(node, ast.For)
            factor = (self.a.for_cost if is_for else self.a.while_cost)(node, self.fn, loops)
            self.factors[node] = factor
            head = self.expr(node.iter if is_for else node.test, loops)
            inner = biggest(self.block(node.body, loops + [node]), ONE if is_for else head)
            return biggest(head, factor.times(inner), self.block(node.orelse, loops))
        if isinstance(node, ast.AugAssign):
            doubling = isinstance(node.value, ast.ListComp) and name_of(node.value.generators[0].iter) == name_of(node.target)
            if doubling and loops:
                cost = EXP.because("list doubles each round", node)
                self.uses(cost)
                return cost
            if self.a.kind(node.target, self.fn) in ("list", "str") and not isinstance(node.target, ast.Subscript):
                self.grow(node.target, node.value, node, loops)
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Subscript) and self.a.kind(target.value, self.fn) == "dict":
                    self.grow(target, node.value, node, loops)
        costs = []
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.expr):
                costs.append(self.expr(child, loops))
            elif isinstance(child, ast.stmt):
                costs.append(self.statement(child, loops))
            elif isinstance(child, (ast.ExceptHandler, ast.withitem, ast.match_case)):
                costs.append(self.statement(child, loops))
        return biggest(ONE, *costs)

    def grow(self, target, item, node, loops):
        name = name_of(target)
        if not name or self.a.is_fixed(target, self.fn):
            return
        size = ONE
        if item is not None and (isinstance(item, ast.Subscript) and isinstance(item.slice, ast.Slice)
                                 or self.a.kind(item, self.fn) in ("list", "set", "dict")
                                 and not isinstance(item, (ast.List, ast.Tuple)) and not self.a.is_fixed(item, self.fn)):
            size = N.because("copied item", node)
        if any(isinstance(loop, ast.While) and names_in(loop.test) & shrunk(loop.body) for loop in loops) \
                and isinstance(item, ast.Name):
            size = ONE  # the levels of a BFS hold n items in total
        for loop in reversed(loops):
            if name in {n for n, _, _ in assignments(loop.body)}:
                break  # starts again empty on each round
            size = self.factors[loop].times(size)
        if size.key != ONE.key:
            self.uses(size.because(f"{name} grows", node))

    def expr(self, node, loops):
        if isinstance(node, ast.Lambda):
            return ONE
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return self.comprehension(node, loops)
        inner = biggest(ONE, *(self.expr(c, loops) for c in ast.iter_child_nodes(node)
                               if isinstance(c, (ast.expr, ast.Slice))),
                        *(self.expr(k.value, loops) for k in getattr(node, "keywords", [])))
        if isinstance(node, ast.Call):
            return biggest(inner, self.call(node, loops))
        if isinstance(node, ast.Compare) and isinstance(node.ops[0], (ast.In, ast.NotIn)):
            box = node.comparators[0]
            values = isinstance(box, ast.Call) and called(box) == "values"
            if (self.a.kind(box, self.fn) in ("list", "str") or values) and not self.a.is_fixed(box, self.fn):
                return biggest(inner, N.because("'in' searches a list or string", node))
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
            part = node.slice
            short = self.a.is_fixed(node.value, self.fn) or (
                part.upper is not None and self.a.is_fixed(part.upper, self.fn)
                and not isinstance(part.upper, ast.UnaryOp))
            if not short and isinstance(node.ctx, ast.Load):
                cost = N.because("slice makes a copy", node)
                self.uses(cost)
                return biggest(inner, cost)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult)):
            sides = [s for s in (node.left, node.right) if self.a.kind(s, self.fn) == "list"]
            if sides and not self.a.is_fixed(node, self.fn):
                cost = N.because("builds a list", node)
                self.uses(cost)
                return biggest(inner, cost)
        return inner

    def comprehension(self, node, loops):
        total = ONE
        parts = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
        before, self.space = self.space, ONE
        body = biggest(ONE, *(self.expr(p, loops) for p in parts),
                       *(self.expr(test, loops) for g in node.generators for test in g.ifs))
        item_space, self.space = self.space, before
        for gen in node.generators:
            count = self.a.repeats(gen.iter, self.fn, loops)
            if count.key != ONE.key:
                total = total.times(count.because("loop", node))
        if isinstance(node, ast.GeneratorExp):
            self.uses(item_space)
        elif total.times(item_space).key != ONE.key:
            self.uses(total.times(item_space).because("builds a collection", node))
        return biggest(total.times(body), *(self.expr(g.iter, loops) for g in node.generators))

    def call(self, node, loops):
        name, args = called(node), node.args
        target = self.a.find(node, self.fn)
        if target:
            if target is self.fn:
                return ONE
            time, space = self.a.analyze(target)
            self.uses(space)
            renewed = {n for loop in loops for n, _, _ in assignments(loop.body)}
            if target.markers and not target.markers & renewed:
                self.shared.append(time)
                return ONE
            return time
        first_fixed = bool(args) and self.a.is_fixed(args[0], self.fn)
        if is_method(node):
            box = node.func.value
            kind = self.a.kind(box, self.fn)
            if name in GROW:
                self.grow(box, args[-1] if args else None, node, loops)
            if name == "sort" and not self.a.is_fixed(box, self.fn):
                self.uses(N.because("sorting", node))
                return NLOGN.because("sorting", node)
            if name == "pop" and args and kind == "list" and isinstance(args[0], ast.Constant) and args[0].value == 0:
                return N.because("pop(0) shifts every item", node)
            if name == "remove" and kind == "list" and not self.a.is_fixed(box, self.fn):
                return N.because("remove() searches the list", node)
            if name == "copy" and not kind:
                kind = "list"
            if name in LINEAR_METHODS and kind and not self.a.is_fixed(box if name != "join" else args[0], self.fn):
                if name in {"extend", "update"} and first_fixed:
                    return ONE
                if name in {"copy", "split", "join", "replace"}:
                    self.uses(N.because(f"{name}() result", node))
                return N.because(f"{name}()", node)
            return ONE
        if name in {"heappush", "heappop", "heapreplace", "heappushpop"}:
            if name == "heappush":
                self.grow(args[0], None, node, loops)
            return LOG.because("heap", node)
        if name in {"nlargest", "nsmallest"}:
            return NLOGN.because(f"{name}()", node)
        if name.startswith("bisect"):
            return LOG.because("binary search", node)
        if first_fixed or not args:
            return ONE
        if name == "sorted":
            self.uses(N.because("sorted() makes a copy", node))
            return NLOGN.because("sorting", node)
        if name in BUILDERS and name not in {"defaultdict", "str"} and not isinstance(args[0], (ast.List, ast.Tuple)):
            if isinstance(args[0], ast.GeneratorExp) and self.a.is_fixed(args[0], self.fn):
                return ONE
            cost = self.a.repeats(args[0], self.fn, loops)
            if cost.key != ONE.key:
                self.uses(cost.because(f"{name}() makes a copy", node))
                return cost.because(f"{name}()", node)
        if name in LINEAR_CALLS and (len(args) == 1 or name in {"reduce", "accumulate"}):
            if isinstance(args[0], ast.GeneratorExp):
                return ONE  # already counted by the generator
            return N.because(f"{name}()", node)
        return ONE


def estimate(source):
    return Analyzer(ast.parse(source)).report()
