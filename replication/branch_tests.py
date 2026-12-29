"""Diagnostics for the general-price methods. Costs are in quarter units."""
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from runpy import run_path

here = Path(__file__).parent
engine = run_path(str(here / "branching.py"))
raw = run_path(str(here / "bounds.py"))
Problem, direct = engine["Problem"], engine["direct"]
Terms, literal, subsets = raw["Terms"], raw["literal"], raw["subsets"]


class Audited(Problem):
    """Enumerate path occurrences explicitly on the small instances only."""
    def loads(self, omitted, limit):
        speed = Counter()
        cost = 0
        stack = [(v,) for v in omitted]
        while stack:
            path = stack.pop()
            v = path[-1]
            if len(path) == limit:
                charge = self.p
            else:
                charge = self.a[path[0]] * self.w[v]
                stack.extend(path + (w,) for w in self.succ[v].elements() if w in omitted)
            cost += charge
            for x in path:
                speed[x] += charge
        result = super().loads(omitted, limit)
        assert result == (speed, cost)
        return result


def reverse_check(problem, inner):
    """Verify cost equality for every omitted set, including all inner choices."""
    def evaluate(omit):
        flow = {}
        cost = problem.base
        for v in reversed(problem.order):
            total = problem.w[v] + sum(k*flow[u] for u,k in problem.succ[v].items())
            drop = total*problem.a[v] < problem.p if omit is None else v in omit
            flow[v] = total if drop else 0
            cost += total*problem.a[v] if drop else problem.p
        return cost, {v for v in flow if flow[v]}

    assert evaluate(None) == (problem.value(inner), inner)
    for omit in subsets(problem.order):
        assert evaluate(omit) == (problem.value(omit), omit)


def best_first(problem):
    """Recompute every candidate deletion. Ties prefer the outermost index."""
    omit = set()
    current = problem.value(omit)
    while True:
        lowest = current
        best = None
        for v in problem.order:
            if v not in omit:
                test = problem.value(omit | {v})
                if test < lowest:
                    lowest, best = test, v
        if best is None:
            return current
        omit.add(best)
        current = lowest


def refine(problem, initial):
    """One strict outer-first pruning pass from a covering solution."""
    trial, value = set(initial), problem.value(initial)
    for v in problem.order:
        if v not in trial:
            next_value = problem.value(trial | {v})
            if next_value < value:
                trial.add(v)
                value = next_value
    return value


def compare(g, p, source=None, stats=None):
    problem = (Audited if source else Problem)(g, p)
    opt, low, width = problem.exact()
    full = problem.value(set())
    order1, order2 = problem.greedy(True), problem.greedy(False)
    color = problem.color()
    cover, dual = problem.cover()
    choices = [set(), order1, order2, color, cover, opt]
    cost = [problem.value(s) for s in choices]
    assert min(cost) == low == cost[-1] and dual <= low
    assert cost[4] - problem.base <= problem.limit() * (dual - problem.base)
    assert (problem.P+1)*(full-cost[3]) >= full-low
    plain = direct(g)
    assert low <= plain
    if source:
        reverse_check(problem, order2)
        ch, weights, roots, lines = source
        assert low == min(a+p*k for a, k in lines) and plain == lines[0][0]
        for omit, amount in zip(choices, cost):
            names = problem.full - omit
            slot_cost = literal(ch, weights, roots, names)[0]
            assert amount == slot_cost + p*len(names) == g.cost(names, p)
        other, test, _ = problem.exact(ordering=problem.order)
        assert test == low == problem.value(other)
        h, b = min(map(len, ch[1:])), max(map(len, ch[1:]))
        rho = raw["bound"](h, b, Q(p, g.unit))
        assert Q(cost[3], low) <= 1 + (rho-1)*Q(problem.P, problem.P+1)
    result = [plain, *cost[:-1], min(plain, *cost[:-1]), low]
    if stats is not None:
        polished = refine(problem, cover)
        assert low <= polished <= cost[4]
        stats["decreases"] += int(polished < cost[4])
        colored = refine(problem, color)
        assert low <= colored <= cost[3]
        stats["pair"] += int(min(cost[1],cost[2]) == low)
        stats["color_refined"] += int(colored == low)
        stats["union"] += int(min(polished, colored, result[-2]) == low)
        stats["matches"] += int(polished == low)
        stats["added"] += int(polished < result[-2])
        stats["best"] += int(min(polished, result[-2]) == low)
    return result, width, sum(sum(edges.values()) for edges in problem.succ.values())


def small(forest, cycles, adaptive):
    eligible = Counter()
    # Distinct constructors for indices 1..4. Choose nondecreasing binary
    # arguments with repetition. A private output supplies a missing use.
    from itertools import combinations_with_replacement as multicomb
    prices = (12, 16, 24)
    # Direct, full, outer, inner, color, cover and minimum of these six.
    table = {
        'binary': [(1,0,173,172,176,32,180), (10,0,173,172,176,76,180),
                   (39,0,156,121,92,68,180)],
        'mixed': [(9,0,67,72,56,33,89), (24,0,80,57,40,42,90),
                  (53,0,82,57,21,58,86)],
        'weighted': [(0,0,46,120,66,52,120), (0,0,66,90,62,66,120),
                     (7,0,94,44,53,72,117)]}
    adaptive_hits = {"binary": (173,173,178), "mixed": (89,88,89),
                     "weighted": (120,112,120)}
    panel_worst = [Q(1)]*7
    two_worst = dynamic_worst = Q(1)
    dynamic_hits = dynamic_unique = 0
    extra = Counter()
    wins = Counter()
    misses, worst = 0, Q(1)
    for tag, arities in (("binary", (2,2,2,2)), ("mixed", (1,2,1,2)),
                         ("weighted", (2,1,2,2))):
        rows = [list(multicomb(range(i), n)) for i, n in enumerate(arities, 1)]
        matches = {p: Counter() for p in prices}
        maxima = {p: [Q(1)]*7 for p in prices}
        width = cases = sets = interacting = 0
        for initial in product(*rows):
            ch = [(), *initial]
            roots = set()
            for i in range(1,5):
                d = sum(row.count(i) for row in initial)
                if d < 2:
                    roots.add(i)
                if d == 0:
                    roots.add(len(ch))
                    ch.append((0,i))
            # Test private paths in addition to the output padding.
            if tag == "weighted":
                v = next(iter(sorted(roots - set(range(1,5)))))
                ch.append((v, 1))
                roots.remove(v)
                roots.add(len(ch)-1)
            weights = [tuple(4 + int(tag == "weighted")*((v + j) % 3)
                             for j in range(len(row))) for v, row in enumerate(ch)]
            lines = [(literal(ch, weights, roots, s)[0], len(s))
                     for s in subsets(range(1, len(ch)))]
            g = Terms(4)
            for v, row in enumerate(ch):
                index = g.intern(v, [(j, weights[v][j], u) for j,u in enumerate(row)])
                assert index == v
            g.roots = roots
            sets += len(lines)
            cases += 1
            for p in prices:
                values, t, arcs = compare(g, p, (ch, weights, roots, lines), extra)
                two_worst = max(two_worst, Q(min(values[2:4]),values[-1]))
                q = Problem(g, p)
                dynamic = best_first(q)
                for old in (set(), q.color(), q.cover()[0]):
                    post = q.value(adaptive(q, old, check=True))
                    assert values[-1] <= post <= q.value(old)
                    if not old:
                        assert dynamic == post
                omit, optimum = cycles(q)
                assert optimum == values[-1] == g.cost(q.full-omit,p)
                try:
                    forest(g, q, values[-1])
                except ValueError as e:
                    if "cycle" not in str(e):
                        raise
                    assert t > 1
                else:
                    assert t <= 1
                    eligible["cases"] += 1
                    eligible["arcs"] += int(arcs > 0)
                    eligible["misses"] += int(values[-2] > values[-1])
                    eligible["adaptive_misses"] += int(dynamic > values[-1])
                assert values[-1] <= dynamic <= values[1]
                dynamic_hits += int(dynamic == values[-1])
                matches[p][7] += int(dynamic == values[-1])
                dynamic_unique += int(dynamic == values[-1] < values[-2])
                dynamic_worst = max(dynamic_worst, Q(dynamic, values[-1]))
                width = max(t, width)
                interacting += int(arcs > 0)
                if values[:6].count(values[-2]) == 1:
                    wins[values.index(values[-2])] += 1
                misses += int(values[-2] > values[-1])
                worst = max(worst, Q(values[-2], values[-1]))
                for j, v in enumerate(values[:-1]):
                    matches[p][j] += int(v == values[-1])
                    maxima[p][j] = max(maxima[p][j], Q(v, values[-1]))
        assert (cases, sets, interacting, width) == {
            "binary": (180, 12800, 468, 2), "mixed": (90, 7040, 256, 2),
            "weighted": (120, 17728, 302, 2)}[tag]
        print(tag, "graphs, subsets, interacting price cases, max width", cases, sets,
              interacting, width)
        for p, expected, hits in zip(prices, table[tag], adaptive_hits[tag]):
            assert matches[p][7] == hits
            assert tuple(matches[p][j] for j in range(7)) == expected
            panel_worst = list(map(max, panel_worst, maxima[p]))
            print(tag, p//4, "exact ties", [matches[p][j] for j in range(7)],
                  "max ratios", " ".join(map(str, maxima[p])), "adaptive", matches[p][7])
    assert panel_worst == [Q(32,11),Q(5,3),Q(11,9),Q(5,4),Q(5,4),Q(36,25),Q(145,137)]
    assert extra == Counter(added=1, best=1163, decreases=671, matches=1048,
                            pair=1126, color_refined=1064, union=1163)
    assert (two_worst,dynamic_hits,dynamic_unique,dynamic_worst) == (Q(145,133),1142,8,Q(14,13))
    print("two-pass max, best-first hits, new minima, max",two_worst,
          dynamic_hits, dynamic_unique, dynamic_worst)
    print("pruning comparisons", sorted(extra.items()))
    print("unique wins", [wins[i] for i in range(6)], "best misses, maximum", misses, worst)
    print("Table 3 oriented forests", sorted(eligible.items()))
    assert eligible == Counter(cases=1017, arcs=873, misses=5, adaptive_misses=28)
    assert misses == 8 and worst == Q(145, 137)
    assert [wins[i] for i in range(6)] == [0, 0, 75, 77, 26, 2]


def families():
    # Repeated children at every level. Exponentially many path occurrences.
    g = Terms()
    v = g.intern("a")
    for _ in range(70):
        v = g.intern("f", [(0,1,v), (0,1,v)])
    g.roots = {v}
    assert direct(g) == 2**71-1
    for p in (3, 4, 6, 32, 128):
        costs, width, arcs = compare(g, p)
        assert width == 1 and arcs == 136
        if p == 128:
            assert costs[1:] == [8973, 3693, 3693, 4563, 8249, 3693, 2533]
        print("doubling", p, "full to exact", costs[1:])
    large = Problem(g, 2**80)
    omit, lower = large.cover()
    assert omit == large.U and large.value(omit) == lower == direct(g)
    # A private binary fork reaches two endpoints inside a candidate body.
    g = Terms()
    z = g.intern("z")
    left = g.intern("x", [(0,1,z)])
    right = g.intern("y", [(0,1,z)])
    fork = g.intern("b", [(0,1,left),(0,1,right)])
    source = g.intern("s", [(0,1,fork)])
    parent = g.intern("t", [(0,1,source),(0,1,source)])
    g.roots = {parent, left, right}
    for p in (4, 6):
        test = Audited(g, p)
        assert test.succ[source] == Counter([left,right])
        opts, low, _ = test.exact()
        assert low == min(g.cost(s,p) for s in subsets(range(1,6)))
        assert low == test.value(opts)
        test.cover()


def high_degree():
    # p disjoint b-child stars with b=p/2, plus a depth-p doubling chain.
    # The chain alone can be analyzed with the valid stronger h=2 cutoff.
    for p in (8, 16, 32, 64):
        b = p//2
        star = Terms()
        z = star.intern("a")
        xs = [star.intern(i, [(0, 1, z)]) for i in range(b)]
        center = star.intern("r", [(0, 1, i) for i in xs])
        last = star.intern("s", [(0, 1, center)])
        star.roots = set(xs + [center, last])
        first, width, arcs = compare(star, p)
        assert width == 1 and arcs == b and first[-1] == first[0] == 6*b+3
        assert first[1] == 3*b+3+p*(b+1)
        chain = Terms()
        v = chain.intern("atom")
        for _ in range(p):
            v = chain.intern("double", [(0,1,v), (0,1,v)])
        chain.roots = {v}
        second, width, _ = compare(chain, p)
        assert second[0] == 2**(p+1)-1 and width == 1
        costs = [p*a+c for a,c in zip(first[:6], second[:6])]
        optimum = p*first[-1] + second[-1]
        polished = 0
        for g, copies in [(star, p), (chain, 1)]:
            instance = Problem(g, p)
            polished += copies*refine(instance, instance.cover()[0])
        assert optimum <= polished <= costs[5]
        if p == 64:
            assert costs[1:] == [145665, 14411, 14411, 14657, 16401]
            assert (polished, optimum) == (14411, 13921)
        print("stars and chain", p, "six costs, refined, exact", costs, polished, optimum)


def prefix_limits(adaptive):
    """One path of N-1 candidates above the branching threshold."""
    for h, u in ((1, 2), (1, 4), (1, 8), (2, 2), (2, 4)):
        s = 2*u*u
        p, N = h*s, 16*s
        g = Terms()
        z = v = g.intern("a")
        for _ in range(N-1):
            v = g.intern("f", [(0,1,v)]+[(0,1,z)]*(h-1))
            g.roots.add(v)
        g.roots.add(g.intern("f" if h == 2 else "b", [(0,1,v), (0,1,z)]))
        q = Problem(g, p)
        H = (h+1)*(N-1)+3
        assert q.base == H and len(q.order) == N-1
        # A terminal free stop accounts for the subtraction of p.
        def blocks(length):
            return H-p+(N//length)*(p + h*length*(length-1)//2)
        opt = blocks(2*u)
        assert q.value(set(q.order)-set(q.order[2*u-1::2*u])) == opt
        if u == 2:
            assert q.exact()[1:] == (opt, 1)
        assert direct(g) == blocks(N) and q.value(set()) == blocks(1)
        assert blocks(2) == blocks(s)
        assert [q.value(method) for method in
                (q.greedy(True), q.greedy(False), q.color())] == [blocks(s)]*3
        left, bound = q.cover()
        assert bound <= opt
        L = q.limit()
        assert not left.intersection(q.order[L-1:N-L])
        assert q.value(left) >= H+p*(N-1-2*(L-1))
        refined = refine(q, left)
        # After coloring, every test on an even site sees the omitted odd
        # successor and hence two bodies. The final partial block is free.
        size = 2*((s+3)//4)
        complete, remainder = divmod(N,size)
        expected = H-p + complete*(p+h*size*(size-1)//2)
        if remainder:
            expected += p + h*remainder*(remainder-1)//2
        assert refine(q, q.color()) == expected
        assert refined >= H + h*((N-1-2*(L-1))//s-2)*s*(s+1)//2
        best = q.value(adaptive(q))
        assert best == opt
        if h == 1:
            expected = {8:(825,1247,697), 32:(9441,17087,4833),
                        128:(136065,263663,35713)}
            assert (blocks(s), q.value(left), opt) == expected[p]
            if p == 128:
                assert refined == 134906
        print("prefix h p N, optimum, traversals/color, cover, refined, adaptive",
              h, p, N, opt, blocks(s), q.value(left), refined, best)


def traversal_trees(adaptive):
    """Opposite failures for a price of four times the number of leaves."""
    for depth in (3, 5, 7, 9):
        m = 2**depth
        p = 4*m
        pairs = []
        # One binary constructor throughout, with distinct terminal labels.
        for outward in (True, False):
            g = Terms()
            def pair(x, y):
                return g.intern("f", [(0,1,x), (0,1,y)])
            def fresh():
                return g.intern(("z",len(g.nodes)))
            vs = {}
            if outward:
                for i in reversed(range(1, 2*m)):
                    vs[i] = (pair(vs[2*i],vs[2*i+1]) if i < m
                             else pair(fresh(), fresh()))
                g.roots = set(vs.values())
                for _ in range(m):
                    g.roots.add(pair(vs[1],fresh()))
            else:
                v = fresh()
                for _ in range(m):
                    v = pair(v,fresh())
                vs[1] = v
                for i in range(2,2*m):
                    vs[i] = pair(vs[i//2], fresh())
                    if i >= m:
                        g.roots.update([vs[i],pair(vs[i],fresh())])
            problem = Problem(g, p)
            assert problem.U == set(vs.values())
            H = 9*m-3 if outward else 10*m-4
            assert H == problem.base
            direct_cost = H + sum(2*(m+j)*2**j for j in range(depth+1))
            witness = H + p + sum(2*j*2**j for j in range(depth+1))
            assert problem.value(problem.U-{vs[1]}) == witness
            assert direct(g) == problem.value(problem.U) == direct_cost
            methods = [problem.greedy(True), problem.greedy(False), problem.color()]
            assert methods[int(not outward)] == problem.U
            cover, dual = problem.cover()
            assert dual == witness == problem.value(cover)
            if depth == 3:
                assert problem.exact()[1:] == (witness, 1)
            if depth <= 5:
                assert best_first(problem) == witness
            assert problem.value(cover)-H <= problem.limit()*(dual-H)
            dynamic = adaptive(problem)
            assert problem.value(dynamic) == witness
            pairs.append([problem.value(s) for s in [*methods, cover, dynamic]] +
                         [direct_cost, witness])
        costs = [a+b for a,b in zip(*pairs)]
        assert min(costs[:2]) >= 2*m*(2*m-1)
        expected = {32:(553,505,345), 128:(5793,6145,1889),
                    512:(74369,90145,9601), 2048:(1092097,1409185,46593)}
        traverse, color, exact = expected[p]
        assert costs[:4] == [traverse,traverse,color,exact]
        assert costs[-1] == exact
        print("binary pair p, outer inner color cover adaptive direct optimum",p,costs)


def joined_trees(forest):
    """Check the connected modification of the opposite traversal examples."""
    for depth in (3, 4, 6, 8):
        m = 1 << depth
        g = Terms()
        def fresh():
            return g.intern(("z",len(g.nodes)))
        def pair(a, b):
            return g.intern("f", [(0,1,a),(0,1,b)])
        root = fresh()
        for _ in range(m):
            root = pair(root, fresh())
        inner = {1:root}
        for i in range(2,2*m):
            inner[i] = pair(inner[i//2],fresh())
            if i >= m:
                g.roots.update([inner[i], pair(inner[i],fresh())])
        outer = {}
        for i in reversed(range(1,2*m)):
            if i >= m:
                outer[i] = pair(inner[m] if i == m else fresh(), fresh())
            else:
                outer[i] = pair(outer[2*i], outer[2*i+1])
        g.roots.update(outer.values())
        for _ in range(m):
            g.roots.add(pair(outer[1],fresh()))
        for p in (4*m,8*m-1):
            q = Problem(g,p)
            assert q.U == set(inner.values()) | set(outer.values())
            assert q.succ[outer[m]] == Counter([inner[m]])
            assert set(outer.values()) <= q.greedy(True)
            assert set(inner.values())-{inner[m]} <= q.greedy(False)
            witness = q.value(q.U-{outer[1], inner[1], inner[m]})
            separate = q.base + 2*p + 4*sum(j*2**j for j in range(depth+1))
            assert witness <= separate+p
            assert min(q.value(q.greedy(order)) for order in (True,False)) >= 2*m*(2*m-2)
            exact = forest(g, q)[0][1]
            cover, dual = q.cover()
            assert dual <= exact <= min(witness, q.value(cover))
            expected = {32:369, 63:431, 64:857, 127:983, 256:4373, 511:4883,
                        1024:21393, 2047:23439}
            assert exact == expected[p]
            if p == 1024:
                assert q.value(cover) == 22389
            print("joined price, optimum, covering", p, exact, q.value(cover))
    print("joined binary families: 8 connected checks passed")


def run(rows, forest, cycles, adaptive):
    print("method order: direct full outer inner color cover best exact")
    small(forest, cycles, adaptive)
    families()
    high_degree()
    prefix_limits(adaptive)
    traversal_trees(adaptive)
    joined_trees(forest)
    corpus = run_path(str(here / "checks.py"))["corpus"]
    for j, (indexed, annotated) in enumerate([(True,False), (True,True), (False,False)], 1):
        g = corpus(rows, indexed, annotated)
        for p in (3, 4, 6):
            costs, width, arcs = compare(g, p)
            forest(g, Problem(g, p), costs[-1])
            if j == 1 and p == 6:
                assert costs == [21582,22433,20984,20969,20991,20973,20969,20969]
            print("Unicode", j, "price", p, "width", width, "arcs", arcs, "costs", costs)
