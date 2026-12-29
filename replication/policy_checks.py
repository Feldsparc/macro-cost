"""Exact and heuristic checks on one-output unordered binary terms."""
from pathlib import Path
from runpy import run_path

checks = run_path(str(Path(__file__).with_name("forest_checks.py")))
panel, both, subsets = checks["panel"], checks["both"], checks["subsets"]
Problem = panel["Problem"]


class Binary(panel["Terms"]):
    def fresh(self):
        return self.intern(("z", len(self.nodes)))

    def pair(self, x, y):
        return self.intern("f", [(0, 1, x), (0, 1, y)])

    def output_list(self, entries):
        term = self.fresh()
        for x in entries:
            term = self.pair(x, term)
        self.roots = {term}


def adaptive(q, initial=(), check=False):
    """All marginal prices in two sweeps. Ties prefer the highest index."""
    drops = set(initial)
    while True:
        left, right = q.a.copy(), q.w.copy()
        for v in q.order:
            if v in drops:
                for w, m in q.succ[v].items():
                    left[w] += left[v]*m
        for v in reversed(q.order):
            if v in drops:
                for w, m in q.pred[v].items():
                    right[w] += right[v]*m
        if check:
            before = q.value(drops)
        delta, choice = 0, None
        for v in q.order:
            if v not in drops:
                change = left[v]*right[v]-q.p
                if check:
                    assert q.value(drops | {v}) - before == change
                if change < delta:
                    delta, choice = change, v
        if choice is None:
            return drops
        drops.add(choice)


def serial(q, forget=False, descending=True):
    """Process one tight site at a time. The second option discards frozen loads."""
    from fractions import Fraction
    order = q.order if descending else list(reversed(q.order))
    limit = q.limit()
    omit = set(order)
    loads = {u:Fraction(0) for u in order}
    now = Fraction(0)
    while omit:
        speed, _ = q.loads(omit, limit)
        if forget:
            next_time = Fraction(q.p, max(speed.values()))
            assert next_time >= now
            now = next_time
            if now > 1:
                break
            chosen = next(v for v in order if v in omit and speed[v]*now == q.p)
            omit.remove(chosen)
        else:
            now_step = min((q.p-loads[u])/speed[u] for u in omit)
            now += now_step
            if now > 1:
                break
            for v in omit:
                loads[v] += speed[v]*now_step
            # Stale contributions count. A residual singleton forces a
            # zero time step at every other tie, even at time one.
            for v in order:
                if v in omit and loads[v] == q.p:
                    omit.remove(v)
                    if len(order) < 60:
                        break
    return omit


def controls(q):
    def inner(initial):
        omitted = set(initial)
        value = q.value(omitted)
        for v in reversed(q.order):
            if v not in omitted:
                trial = q.value(omitted | {v})
                if trial < value:
                    value = trial
                    omitted.add(v)
        return value

    color, cover = q.color(), q.cover()[0]
    assert serial(q) == serial(q, descending=False) == cover
    return [inner(color), inner(cover), q.value(adaptive(q, color)),
            q.value(adaptive(q, cover)), q.value(serial(q, True)),
            q.value(serial(q, True, False))]


def costs(g, q):
    color, cover = q.color(), q.cover()[0]
    best = adaptive(q)
    if len(q.U) < 60:
        assert q.value(best) == panel["best_first"](q)
    return [panel["direct"](g), *(q.value(s) for s in
            (set(), q.greedy(True), q.greedy(False), color, cover, best)),
            panel["refine"](q, color), panel["refine"](q, cover)]


def tiny(triangle):
    g = Binary()
    f, z = g.pair, g.fresh()
    if triangle:
        a = f(z, z)
        b = f(a, f(a, a))
        c = f(b, f(f(z, a), b))
        g.roots = {f(c, c)}
        q = panel["Audited"](g, 15)
        assert q.base == 15 and q.U == {a,b,c}
        assert q.succ[c] == {b:2,a:1} and q.succ[b] == {a:3}
        try:
            both(g, q)
        except ValueError as e:
            assert "cycle" in str(e)
        else:
            raise AssertionError("accepted triangle")
        keep, optimum, count = b, 44, 128
        expected = [59,60,48,46,49,60,46,48,48]
    else:
        x = z
        for i in range(1,7):
            x = f(x, x)
            if i == 3:
                keep = x
        g.roots = {x}
        q = panel["Audited"](g, 18)
        optimum, count = 47, 64
        expected = [127,103,55,55,55,103,55,55,55]
    all_costs = {frozenset(s): g.cost(s, q.p) for s in subsets(range(1,len(g.nodes)))}
    assert len(all_costs) == count and min(all_costs.values()) == optimum
    assert [s for s, v in all_costs.items() if v == optimum] == [{keep}]
    assert q.exact()[1] == optimum and costs(g, q) == expected

    def walk(names, removed):
        trials = {v: all_costs[names - {v}] for v in names}
        current = all_costs[names]
        least = min(trials.values(), default=current)
        if least >= current:
            yield current, removed
        else:
            for v, cost in trials.items():
                if cost == least:
                    yield from walk(names - {v}, removed + [v])

    histories = list(walk(frozenset(q.full), []))
    if triangle:
        assert histories == [(46, [b, a])]
        assert [all_costs[frozenset(q.full-{v})] for v in (a,b,c)] == [51,49,51]
    else:
        assert len(histories) == 22 and {x for x,_ in histories} == {47,55}
    rivals = controls(q)
    assert rivals == ([46]*4 + [44,44] if triangle else [55]*4 + [47,47])
    print("tiny controls", q.p, rivals)
    print("one output price, subsets, policies, optimum, adaptive histories",
          q.p, count, expected, optimum, len(histories))


def star(g, n, start, terms):
    padding = g.fresh()
    v = start
    for _ in range(n):
        v = g.pair(v, padding)
    parents = {g.pair(v, g.fresh()) for _ in range(n)}
    for u in sorted(parents):
        terms.extend([u]*(n*n+1))
    return v, parents


def stars():
    for n in (2,4,8,16):
        g, entries = Binary(), []
        x, parents = star(g, n, g.fresh(), entries)
        g.output_list(entries)
        p = 2*n**3
        q = Problem(g, p)
        assert q.U == parents | {x} and q.base == 1+2*(n**3+3*n)
        assert adaptive(q) == {x}
        solution = both(g, q, q.base+2*p)
        assert solution[0][0] == parents
        charge = q.value({x})
        assert charge == q.base+n*p+2*n*(n-1) == g.cost(parents, p)
        print("star n, exact, adaptive", n, solution[0][1], charge)


def connected(r, shifted=False):
    g, entries = Binary(), []
    n, k = 2*r*r, 4*r**3
    p, length = k*k, 2*k*k
    hub = g.pair(g.fresh(), g.fresh())
    centers = dict(star(g, n, hub, entries) for _ in range(k))
    tops = {}
    if shifted:
        entries = []
        for parents in centers.values():
            for u in sorted(parents):
                v = g.pair(u, g.fresh())
                tops[v] = u
                entries.extend([u]*(n*n) + [v,v])
    pad = g.fresh()
    path = [hub]
    for _ in range(1, length):
        path.append(g.pair(path[-1], pad))
    entries.extend(path[1:])
    entries.append(path[-1])
    g.output_list(entries)
    q = Problem(g, p)
    assert q.base == 1+2*(2*length+k*n*(n*n+3)) + 4*len(tops)
    assert q.full == q.U == set(tops) | set(path) | set(centers) | set.union(*centers.values())
    assert q.a[hub] == k and q.w[hub] == 2 and not q.succ[hub]

    def check(u, v, demand, weight):
        assert q.succ[u] == {v:1} and q.a[u] == demand and q.w[u] == weight

    for x, parents in centers.items():
        check(x, hub, n-1, 2*n)
        for u in parents:
            check(u, x, n*n, 2)
    for i in range(1, length):
        check(path[i], path[i-1], 1, 2)
    for v, u in tops.items():
        check(v, u, 1, 2)
    witness = set(centers) | set(path[::k])
    explicit = q.base + p*(2*k + length//k) + length*(k-1)
    explicit += 4*len(tops)
    assert g.cost(witness, p) == explicit == q.value(q.U - witness)
    exact = both(g, q)[0][1]
    if shifted:
        color, cover = q.color(), q.cover()[0]
        assert set(centers) | set(tops) <= color
        parents = set(tops.values())
        assert parents.isdisjoint(color)
        after = adaptive(q, color)
        assert parents.isdisjoint(after)
        alternate = adaptive(q, cover)
        values = [q.value(u) for u in (color, after, cover, alternate)]
        if r == 2:
            assert parents | set(tops) <= cover
            assert set(centers).isdisjoint(cover | alternate)
            assert [exact,*values] == [238207,1360385,438335,2164169,238387]
        else:
            assert [exact,*values] == [655,721,657,941,659]
        assert exact <= min(*values,explicit)
        assert values[1] >= n*k*p
        print("shifted p, optimum, color, adaptive-color, cover, adaptive-cover",p,exact,*values)
        return
    methods = costs(g, q)
    assert exact <= min(*methods, explicit)
    if r == 1:
        assert q.exact()[1] == exact == min(methods) == 591
        assert methods == [1583,945,657,687,657,829,609,591,639]
    if r == 2:
        assert exact == 236159 and min(methods) == 436799
        assert methods == [4570623,2434561,1158657,1359359,1158657,2162121,
                           436799,638015,1137203]
    rivals = controls(q)
    assert exact <= min(rivals)
    assert rivals == ([591,643,591,595,599,599] if r == 1 else
                      [638015,1137203,236159,236339,244501,244481])
    print("connected controls", p, rivals)
    print("connected p, base, witness, exact, policies", p, q.base, explicit, exact, methods)


def all_in_stars():
    from itertools import product
    stats = [0, 0, 0]
    for k in (1,2,3):
        for data in product(tuple(product((1,2),(1,2,4))), repeat=k):
            for width in (4,9,25):
                g = panel["Terms"](4)
                z = g.intern("z")
                x = g.intern("x", [(0,width,z)])
                g.roots.add(x)
                for i, (m,a) in enumerate(data):
                    leaf = g.intern(("u",i), [(0,4+i,x)]*m)
                    g.roots.add(leaf)
                    for j in range(a):
                        g.roots.add(g.intern(("o",i,j), [(0,4,leaf)]))
                for keep_root in (True, False):
                    if not keep_root:
                        if sum(m for m,_ in data) < 2:
                            continue
                        g.roots.remove(x)
                    full, d, weight = g.profile()
                    start = max((d[v]-1)*weight[v] for v in full)
                    for p in (start+1,2*start,4*start):
                        q = Problem(g, p)
                        assert q.U == full and len(q.U) == k+1
                        values = {frozenset(s):g.cost(full-s,p) for s in subsets(full)}

                        def histories(s):
                            move = min((values[s|{v}] for v in full-s), default=values[s])
                            if move >= values[s]:
                                yield values[s]
                            else:
                                for v in full-s:
                                    if values[s|{v}] == move:
                                        yield from histories(s|{v})

                        optimum = min(values.values())
                        final = list(histories(frozenset()))
                        assert q.value(adaptive(q)) in final
                        assert max(final) >= optimum == both(g, q)[0][1]
                        assert q.h*(max(final)-q.base)**3 <= 8*p*(optimum-q.base)**3
                        stats[0] += 1
                        stats[1] += len(final)
                        stats[2] += int(len(set(final)) > 1)
    print("in-star prices, histories, variable outcomes", stats)


def forgetting():
    """One partition of the right side per group size. Unit-cost syntax."""
    from math import lcm
    for k in (2,3,4):
        m = lcm(*range(2, k+2))
        p = k**4
        g = panel["Terms"]()
        right, left = [], []
        for i in range(m):
            v = g.intern(("z",i))
            for _ in range(k**3):
                v = g.intern("unary", [(0,1,v)])
            right.append(v)
        for size in range(2, k+2):
            for j in range(0, m, size):
                slots = [(0,1,v) for v in right[j:j+size]]
                u = g.intern(("group",size), slots)
                left.append(u)
                g.roots.add(u)
                for h in range(k):
                    g.roots.add(g.intern(("copy",h), [(0,1,u)]))
        q = Problem(g,p)
        assert q.U == set(right + left) and not (set(right) & set(left))
        assert q.base == m*k**3 + m*k + (2*k+1)*len(left)
        for descending in (True,False):
            assert serial(q, True, descending) == set(right)
        trial = q.value(set(right))
        target = q.value(set(left))
        assert trial == g.cost(set(left),p) == q.base + len(left)*p + m*(k-1)*k**3
        assert target == g.cost(set(right),p) == q.base + m*p + m*k*k
        print("discard k, right, left, cost, feasible", k,m,len(left),trial,target)


def out_stars():
    # Compare binary trees and a family with minimum arity growing as n.
    for n in (3,5,8,16):
        for h in (2,n):
            g = panel["Terms"]()
            def fresh():
                return g.intern(("z",len(g.nodes)))

            def node(args):
                assert len(args) == h
                return g.intern("f", [(0,1,v) for v in args])

            p = (2 if h==2 else 1)*n**3
            leaves = []
            for _ in range(n):
                t = fresh()
                pad = fresh()
                for _ in range(p//(n*h)):
                    t = node([t]+[pad]*(h-1))
                leaves.append(t)
            if h == 2:
                center = leaves[0]
                for leaf in leaves[1:]:
                    center = node([center,leaf])
            else:
                center = node(leaves)
            g.roots.update(leaves)
            for _ in range(n):
                g.roots.add(node([center]+[fresh()]*(h-1)))
            q = Problem(g,p)
            assert q.U == {center,*leaves} and q.h == h
            assert q.a[center] == n-1 and q.a[center]*q.w[center] < p//n
            assert all(q.a[v]==1 and q.w[v]==p//n for v in leaves)
            assert adaptive(q) == {center}
            exact = both(g,q)[0][1]
            assert exact == q.base + 2*p
            value = q.value({center})
            assert value == q.base + n*p + q.a[center]*q.w[center]
            assert (value-q.base)**3 <= 8*p*(exact-q.base)**3
            # Keep the terms fixed and lower the price by one. No zero
            # marginal remains after deleting the unique best center.
            strict = Problem(g,p-1)
            assert strict.U == q.U and adaptive(strict) == {center}
            assert all(strict.value({center,v}) == strict.value({center})+1
                       for v in leaves)
            assert both(g,strict)[0][1] == exact-1
            print("out-star h, leaves, price, exact, adaptive, adaptive at price-1",
                  h,n,p,exact,value,strict.value({center}))


def run():
    out_stars()
    connected(1, True)
    connected(2, True)
    forgetting()
    all_in_stars()
    print("order direct full outer inner color cover adaptive prune-color prune-cover")
    print("controls inner-color inner-cover adaptive-color adaptive-cover "
          "discard-descending discard-ascending")
    tiny(True)
    tiny(False)
    stars()
    connected(1)
    connected(2)
