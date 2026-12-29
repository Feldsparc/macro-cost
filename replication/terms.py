"""Cost-optimal naming in the tractable price interval, with exact integer scaling.

A key consists of a symbol and a tuple of (position label, scaled cost, child id).
Children with the same position label are unordered and receive equal costs.
Assign distinct labels for ordered positions. Count multiplicity in either case.
"""
from collections import defaultdict


class Terms:
    def __init__(self, unit=1):
        if unit <= 0:
            raise ValueError('scale must be positive')
        self.unit = unit
        self.nodes = []
        self.index = {}
        self.roots = set()

    def intern(self, symbol, slots=()):
        slots = tuple(sorted(slots))
        costs = {}
        for pos, price, child in slots:
            if price < self.unit or not 0 <= child < len(self.nodes):
                raise ValueError("invalid slot price or non-prior child")
            if costs.setdefault(pos, price) != price:
                raise ValueError("unequal costs for exchangeable slots")
        key = symbol, slots
        if key not in self.index:
            self.index[key] = len(self.nodes)
            self.nodes.append(key)
        return self.index[key]

    def profile(self):
        """Indegrees count occurrences in distinct bodies and root positions."""
        degree = [int(i in self.roots) for i in range(len(self.nodes))]
        for _, args in self.nodes:
            for _, _, child in args:
                degree[child] += 1
        if not all(degree):
            raise ValueError("discard unreachable nodes before selection")
        full = {v for v, (_, slots) in enumerate(self.nodes) if degree[v] >= 2 and slots}
        weight = []
        for _, slots in self.nodes:
            weight.append(sum(c + (0 if j in full else weight[j]) for _, c, j in slots))
        return full, degree, weight

    def forest(self, p):
        """Return the full sharing set, omission gains, and parent-to-child arcs."""
        if not 0 < p <= 2 * self.unit:
            raise ValueError("forest selection requires 0 < p <= 2")
        full, degree, weight = self.profile()
        gains, arcs = {}, {}
        for v in range(len(self.nodes)):
            if v in full and (degree[v] - 1) * weight[v] < p:
                gains[v] = p - weight[v]
                ((_, _, child),) = self.nodes[v][1]
                if child in gains:
                    arcs[v] = child
        return full, gains, arcs

    def choose(self, p, order="exact"):
        full, gain, arc = self.forest(p)
        incoming = defaultdict(list)
        for v, child in arc.items():
            incoming[child].append(v)
        omit = set()
        if order in {"outer", "inner"}:
            # A second endpoint cannot save anything after its neighbor is omitted.
            for v in (reversed(gain) if order == "outer" else gain):
                if arc.get(v) not in omit and omit.isdisjoint(incoming[v]):
                    omit.add(v)
        else:
            if order != "exact":
                raise ValueError("unknown traversal")
            take, skip = {}, {}
            for v in reversed(gain):
                take[v] = gain[v] + sum(skip[u] for u in incoming[v])
                skip[v] = sum(max(take[u], skip[u]) for u in incoming[v])
            for v in gain:
                if arc.get(v) not in omit and take[v] > skip[v]:
                    omit.add(v)
        return full - omit

    def emit(self, names):
        """Build actual term bodies iteratively. References are integer node IDs."""
        bodies = []
        for symbol, slots in self.nodes:
            bodies.append((symbol, tuple((label, w, j if j in names else bodies[j])
                                         for label, w, j in slots)))
        return ([r if r in names else bodies[r] for r in sorted(self.roots)],
                {i: bodies[i] for i in sorted(names)})

    def readback(self, program, p):
        """Charge each written slot. Re-intern expanded bodies without unfolding."""
        roots, definitions = program
        total = self.unit * len(roots) + p * len(definitions)
        resolved = {}

        def read(term):
            nonlocal total
            stack = [(term, False)]
            ids = []
            while stack:
                part, seen = stack.pop()
                if isinstance(part, int):
                    ids.append(resolved[part])
                    continue
                symbol, slots = part
                if seen:
                    first = len(ids) - len(slots)
                    args = tuple(sorted((pos, cost, ids[first+i])
                                        for i, (pos, cost, _) in enumerate(slots)))
                    del ids[first:]
                    ids.append(self.index[(symbol, args)])
                else:
                    stack.append((part, True))
                    for _, cost, child in reversed(slots):
                        total += cost
                        stack.append((child, False))
            if len(ids) != 1:
                raise ValueError("invalid term")
            return ids[0]

        for name, body in definitions.items():
            resolved[name] = read(body)
            if resolved[name] != name:
                raise ValueError("definition does not expand to its named subterm")
        # Reading each output also charges its written slots, even under -O.
        expanded = {read(term) for term in roots}
        if expanded != self.roots:
            raise ValueError("output expansions differ from the language")
        return total

    def cost(self, names, p):
        return self.readback(self.emit(names), p)

    def paths(self, p):
        """Select exactly for p <= least total cost of a branching node.

        The table is indexed by the next retained downstream name.
        The sentinel -1 means the end of the candidate component.
        """
        if p <= 0 or any(len(a) > 1 and p > sum(w for _, w, _ in a)
                         for _, a in self.nodes):
            raise ValueError("price outside the tractable interval")
        full, degree, weight = self.profile()
        before = defaultdict(list)
        endpoint = {}
        dist = {-1: 0}
        for v, (_, args) in enumerate(self.nodes):
            if v in full:
                if (degree[v]-1)*weight[v] >= p:
                    continue
                if len(args) != 1:
                    raise ValueError("expected a unary candidate")
                x = args[0][2]
                while x not in full and self.nodes[x][1]:
                    ((_, _, x),) = self.nodes[x][1]
                end = x if x in endpoint else -1
                endpoint[v] = end
                before[end].append(v)
                dist[v] = weight[v] + dist[end]
        best = {}
        keep = {}
        for v in reversed(endpoint):
            e = degree[v] - len(before[v])
            head = p + sum(best[u, v] for u in before[v])
            j = endpoint[v]
            while True:
                path = dist[v] - dist[j]
                omit = e*path + sum(best[u, j] for u in before[v])
                retain = head + path
                best[v, j] = min(omit, retain)
                keep[v, j] = retain <= omit
                if j == -1:
                    break
                j = endpoint[j]
        names = full.difference(endpoint)
        todo = [(v, -1) for v in before[-1]]
        while todo:
            v, j = todo.pop()
            if keep[v, j]:
                names.add(v)
                j = v
            todo.extend((u, j) for u in before[v])
        estimate = (self.cost(full, p) - sum(p + weight[v] for v in endpoint)
                    + sum(best[v, -1] for v in before[-1]))
        return names, estimate
