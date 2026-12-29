"""Exact names on an oriented candidate forest. Integer-scaled branching.Problem."""
from collections import Counter
from fractions import Fraction
from heapq import merge
from itertools import groupby
from types import SimpleNamespace
from typing import NamedTuple


class Segment(NamedTuple):
    start: Fraction   # inclusive, tie broken towards the smaller slope
    cost: int         # subtree charge excluding crossing paths
    slope: int        # includes cut multiplicity
    trace: tuple      # child segment indices, empty when retained


def _push(hull, cost, slope, trace):
    """Slopes arrive in strictly decreasing order, including the final zero."""
    while hull:
        _, a, b, _ = hull[-1]
        cut = Fraction(cost - a, b - slope)
        if cut > hull[-1].start:
            break
        hull.pop()
    hull.append(Segment(cut if hull else Fraction(0), cost, slope, trace))


def _table(b, c, m, price, left, right):
    # Sorted union by successive two-way merges, at most k keys per merge.
    starts = [Fraction(0)]
    for table in left:
        starts = [x for x, _ in groupby(merge(starts, (s.start for s in table)))]
    i = [0] * len(left)
    j = [len(table)-1 for table in right]
    hull = []
    for x in starts:
        a, d = 0, b
        for u, table in enumerate(left):
            while i[u]+1 < len(table) and table[i[u]+1].start <= x:
                i[u] += 1
            line = table[i[u]]
            a += line.cost
            d += line.slope
        # d decreases across intervals. Query each outgoing table backwards.
        a += c*d
        for u, table in enumerate(right):
            while table[j[u]].start > d:
                j[u] -= 1
            line = table[j[u]]
            a += line.cost + d*line.slope
        _push(hull, a, m*d, tuple(i+j))
    _push(hull, price + sum(t[0].cost for t in left + right), 0, ())
    return hull


def _build(problem, seeds):
    parent, visit, roots = {}, [], []
    for seed in seeds:
        if seed in parent:
            continue
        roots.append(seed)
        parent[seed] = None
        todo = [seed]
        while todo:
            v = todo.pop()
            visit.append(v)
            for neighbors in (problem.pred[v], problem.succ[v]):
                for w in neighbors:                 # parallel slots form one edge
                    if w == parent[v]:
                        continue
                    if w in parent:
                        raise ValueError("cycle in undirected candidate graph")
                    parent[w] = v
                    todo.append(w)

    children, messages = {}, {}
    for v in reversed(visit):
        up = parent[v]
        b, c = problem.a[v], problem.w[v]
        incoming, outgoing = problem.pred[v], problem.succ[v]
        if up in incoming:
            b, c = c, b
            incoming, outgoing = outgoing, incoming
        m = 1 if up is None else outgoing[up]
        left = list(incoming)
        right = [u for u in outgoing if u != up]
        children[v] = left + right
        messages[v] = _table(b, c, m, problem.p,
                             [messages[u] for u in left],
                             [messages[u] for u in right])
    return roots, children, messages


def _trace(children, messages, todo):
    omitted = set()
    while todo:
        v, index = todo.pop()
        line = messages[v][index]
        if line.slope:
            omitted.add(v)
        for i, u in enumerate(children[v]):
            todo.append((u, line.trace[i] if line.slope else 0))
    return omitted


def select(problem, reverse=False):
    """Return omitted sites, cost, largest envelope and total piece count.

    Pass reverse=True to start components in the opposite topological order.
    No numerical price bound or chosen elimination order is required.
    """
    seeds = reversed(problem.order) if reverse else problem.order
    roots, children, messages = _build(problem, seeds)
    cost = problem.base + sum(messages[v][0].cost for v in roots)
    omitted = _trace(children, messages, [(v, 0) for v in roots])
    counts = [len(t) for t in messages.values()]
    return omitted, cost, max(counts, default=0), sum(counts)


class _Part:
    """Induced graph with no first-copy charge. Keep adjusted demands as given."""
    def __init__(self, q, sites, order=None):
        self.order = [v for v in q.order if v in sites] if order is None else order
        self.a = {v:q.a[v] for v in sites}
        self.w = q.w
        self.p, self.base = q.p, 0
        self.succ = {v:Counter() for v in sites}
        self.pred = {v:Counter() for v in sites}
        for u in sites:
            for v, m in q.succ[u].items():
                if v in sites:
                    self.succ[u][v] = self.pred[v][u] = m


def _neighbors(q, v):
    return q.pred[v].keys() | q.succ[v].keys()


def _extract(q, seed, available):
    found = {seed}
    available.remove(seed)
    stack = [seed]
    while stack:
        for w in _neighbors(q, stack.pop()):
            if w in available:
                found.add(w)
                available.remove(w)
                stack.append(w)
    return found


def _core(q):
    degree = {v:len(_neighbors(q, v)) for v in q.order}
    todo = [v for v in degree if degree[v] < 2]
    while todo:
        v = todo.pop()
        del degree[v]
        for w in _neighbors(q, v):
            if w in degree:
                degree[w] -= 1
                if degree[w] == 1:
                    todo.append(w)
    return set(degree)


def _choose(q, core):
    # Either boundary direction works. Prefer high degree in the core.
    def degree(v):
        return sum(u in core for u in _neighbors(q, v))

    choices = {}
    for v in q.order:
        if v not in core:
            continue
        if not any(u in core for u in q.pred[v]):
            choices[v] = False
        elif not any(u in core for u in q.succ[v]):
            choices[v] = True
    root = max(choices, key=degree)
    if choices[root]:
        # Exchanging endpoint factors is exact even after earlier absorption.
        q = SimpleNamespace(order=list(reversed(q.order)), pred=q.succ,
                            succ=q.pred, a=q.w, w=q.a, base=0, p=q.p)
    return q, root


def _component(q):
    core = _core(q)
    if not core:
        return select(q)[:2]
    # A source in the core may have predecessors in the peeled trees.
    q, root = _choose(q, core)
    inside = {root}
    outside = set(q.order) - core
    for u in q.pred[root]:
        inside.update(_extract(q, u, outside))
    part = _Part(q, inside)
    _, children, messages = _build(part, [root])
    parts, owner = _partition(q, set(q.order) - inside)
    best = None
    for index, line in enumerate(messages[root]):
        _propagate(q, root, line.slope, owner)
        omit, value = _optimize(parts)
        if best is None or line.cost + value < best[1]:
            best = omit, line.cost + value, index
    omit, total, index = best
    omit.update(_trace(children, messages, [(root, index)]))
    return omit, total


def _partition(q, sites):
    """Split an induced graph once, preserving a topological order per part."""
    todo = set(sites)
    groups, group_id = [], {}
    for v in q.order:
        if v in todo:
            found = _extract(q, v, todo)
            for w in found:
                group_id[w] = len(groups)
            groups.append(found)
    orders = [[] for _ in groups]
    for v in q.order:
        if v in sites:
            orders[group_id[v]].append(v)
    parts = [_Part(q, group, order) for group, order in zip(groups, orders)]
    return parts, {v:parts[i] for v,i in group_id.items()}


def _propagate(q, root, slope, owner):
    # Reuse the induced graphs, always reading the original incoming demands.
    for v, m in q.succ[root].items():
        owner[v].a[v] = q.a[v] + slope*m


def _optimize(parts):
    omitted, cost = set(), 0
    for part in parts:
        selected, value = _component(part)
        omitted.update(selected)
        cost += value
    return omitted, cost


def cycles(problem):
    """Any support. Polynomial work at bounded cycle rank per component.

    Recursion branches at a core source or sink of maximum core degree
    among those extremes. Depth is at most the maximum cycle rank plus
    one, often smaller. The pure forest function
    above is iterative. The returned cost includes the first-copy charge.
    """
    parts, _ = _partition(problem, set(problem.order))
    omitted, cost = _optimize(parts)
    return omitted, cost + problem.base
