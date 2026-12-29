"""Selection above the branching threshold. Input is a reachable Terms DAG.
Weights, unit and price are integers on a common scale. No text is expanded.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product


def direct(g):
    sizes = []
    for _, slots in g.nodes:
        sizes.append(sum(cost + sizes[child] for _, cost, child in slots))
    return g.unit * len(g.roots) + sum(sizes[i] for i in g.roots)


class Problem:
    def __init__(self, g, p):
        if p <= 0:
            raise ValueError("expected a positive declaration price")
        self.p = p
        full, d, weight = g.profile()
        self.full = full
        self.base = g.unit * len(g.roots) + sum(c for _, a in g.nodes for _, c, _ in a)
        self.h = min((len(a) for _, a in g.nodes if a), default=1) * g.unit
        self.P = (p + self.h - 1) // self.h
        self.order = [v for v in reversed(range(len(g.nodes))) if v in full
                      and (d[v]-1) * weight[v] < p]
        self.U = set(self.order)
        self.base += p * len(full - self.U)
        self.w = {v: weight[v] for v in self.order}
        self.a = {v: d[v]-1 for v in self.order}
        self.succ = {v: Counter() for v in self.order}
        self.pred = {v: Counter() for v in self.order}
        for v in self.order:
            visit = [v]
            while visit:
                for _, _, u in g.nodes[visit.pop()][1]:
                    if u not in full:
                        visit.append(u)
                    elif u in self.U:
                        self.succ[v][u] += 1
                        self.pred[u][v] += 1

    def value(self, omitted):
        cost = self.base + self.p * (len(self.U) - len(omitted))
        extra = {}
        for v in self.order:
            if v in omitted:
                extra[v] = self.a[v] + sum(m * extra.get(u, 0) for u, m in self.pred[v].items())
                cost += self.w[v] * extra[v]
        return cost

    def greedy(self, outer):
        # Reconsider the current price of inlining, not the original gain.
        cost, omit = self.value(set()), set()
        for v in (self.order if outer else reversed(self.order)):
            trial = self.value(omit | {v})
            if trial < cost:
                cost = trial
                omit.add(v)
        return omit

    def color(self):
        colors, groups, savings = {}, defaultdict(set), Counter()
        for v in self.order:
            excluded = {colors[u] for u in self.pred[v]}
            i = 0
            while i in excluded:
                i += 1
            colors[v] = i
            groups[i].add(v)
            savings[i] += self.p - self.a[v]*self.w[v]
        if not colors:
            return set()
        return groups[max(savings, key=savings.get)]

    def limit(self):
        # k+1 means no candidate path needs a hard constraint.
        j = 1
        while j <= len(self.order) and self.h * ((j+1)**2 // 4) < self.p:
            j += 1
        return j

    def loads(self, omit, limit):
        """Penalty mass of all currently unhit paths through each site."""
        m = min(len(omit), limit)
        if not m:
            return {}, 0

        def prefixes(order, arcs, weight):
            paths, sums = {}, {}
            for v in order:
                if v not in omit:
                    continue
                paths[v] = [1] + [0]*(m-1)
                sums[v] = [weight[v]] + [0]*(m-1)
                for u, mult in arcs[v].items():
                    if u in omit:
                        for j in range(1, m):
                            paths[v][j] += mult * paths[u][j-1]
                            sums[v][j] += mult * sums[u][j-1]
            return paths, sums

        left, demand = prefixes(self.order, self.pred, self.a)
        right, cost = prefixes(reversed(self.order), self.succ, self.w)
        loads = {}
        for v in omit:
            # i and j count edges, so the concatenated length is 1+i+j.
            cumulative = [0]
            for x in cost[v]:
                cumulative.append(cumulative[-1] + x)
            loads[v] = sum(x * cumulative[min(m, limit-1-i)]
                           for i, x in enumerate(demand[v]))
            if m == limit:
                loads[v] += self.p * sum(a*b for a, b in zip(left[v], reversed(right[v])))
        mass = sum(sum(demand[v][:limit-1]) * self.w[v] for v in omit)
        if m == limit:
            mass += self.p * sum(left[v][-1] for v in omit)
        return loads, mass

    def cover(self):
        """Return omitted set and a dual lower bound on the total cost."""
        omit, limit = set(self.U), self.limit()
        now, load = Fraction(0), {v: Fraction(0) for v in omit}
        lower = self.base
        while omit:
            speed, mass = self.loads(omit, limit)
            dt = min(1-now, min((self.p-load[v])/speed[v] for v in omit))
            lower += dt * mass
            now += dt
            for v in omit:
                load[v] += dt * speed[v]
            # Freeze paths at their first selected site. Include all ties.
            tight = {v for v in omit if load[v] == self.p}
            if not tight:
                break
            omit.difference_update(tight)
            if now == 1:
                break
        return omit, lower

    def exact(self, ordering=None):
        """Eliminate bags in a supplied order, or use a min-degree heuristic.

        Each entry uses (extra copies, processed incoming excess) per boundary
        vertex. The witness bit mask is for small-instance reconstruction.
        Returns (omitted, optimum, induced width).
        """
        if ordering is not None and (set(ordering) != self.U or len(ordering) != len(self.U)):
            raise ValueError("invalid elimination order")
        adj = {v: set(self.succ[v]) | set(self.pred[v]) for v in self.order}
        bit = {v: 1 << j for j, v in enumerate(self.order)}
        domains = {v: [0] + list(range(self.a[v], (self.p-1)//self.w[v]+1))
                   for v in self.order}
        waiting = {v: set() for v in self.order}
        tables = {}
        width = cost = result = 0
        for step in range(len(self.order)):
            v = (ordering[step] if ordering is not None
                 else min(adj, key=lambda u: (len(adj[u]), u)))
            later = tuple(sorted(adj.pop(v)))
            width = max(width, len(later))
            bag = (v,) + later
            for u in later:
                adj[u].remove(v)
                adj[u].update(x for x in later if x != u)
            # Process original edges as soon as the first endpoint leaves.
            partial = {}
            for y in product(*(domains[x] for x in bag)):
                incoming = [0] * len(bag)
                for j, u in enumerate(later, 1):
                    if y[0] and y[j]:
                        incoming[0] += self.pred[v][u] * y[j]
                        incoming[j] += self.succ[v][u] * y[0]
                if all(z >= r + (self.a[x] if z else 0)
                       for x, z, r in zip(bag, y, incoming)):
                    partial[y, tuple(incoming)] = (0, 0)
            for child in sorted(waiting[v]):
                sep, entries = tables.pop(child)
                for u in sep:
                    if u != v:
                        waiting[u].remove(child)
                slots = tuple(bag.index(u) for u in sep)
                merged = {}
                for (y, totals), (paid, mask) in partial.items():
                    boundary = tuple(y[j] for j in slots)
                    for increments, (amount, seen) in entries.get(boundary, {}).items():
                        sums = list(totals)
                        for j, inc in zip(slots, increments):
                            sums[j] += inc
                            if y[j] and sums[j] + self.a[bag[j]] > y[j]:
                                break
                        else:
                            key = y, tuple(sums)
                            candidate = paid + amount, mask | seen
                            if key not in merged or candidate < merged[key]:
                                merged[key] = candidate
                partial = merged
            msg = defaultdict(dict)
            for (y, totals), (paid, mask) in partial.items():
                if y[0] and y[0] != totals[0] + self.a[v]:
                    continue
                choices = msg[y[1:]]
                key = totals[1:]
                item = ((paid + y[0]*self.w[v], mask | bit[v]) if y[0]
                        else (paid + self.p, mask))
                if key not in choices or item < choices[key]:
                    choices[key] = item
            if later:
                tables[v] = later, msg
                for u in later:
                    waiting[u].add(v)
            else:
                amount, mask = msg[()][()]
                cost += amount
                result |= mask
        return {v for v in bit if bit[v] & result}, cost + self.base, width
