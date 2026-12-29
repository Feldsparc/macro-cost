"""Independent checks for exact selection on oriented forests."""
from collections import Counter, defaultdict, deque
from itertools import product
from pathlib import Path
from runpy import run_path

here = Path(__file__).parent
method = run_path(str(here / "oriented.py"))
select, cycles = method["select"], method["cycles"]
panel = run_path(str(here / "branch_tests.py"))
Terms, Problem = panel["Terms"], panel["Problem"]
literal, subsets = panel["literal"], panel["subsets"]


def pack(q, omitted):
    """Feasible dual packing by lower-bound circulation on the split forest.

    Realize complementary slackness with one return arc per reachable pair.
    Independent of message slopes, breakpoints, copying and traceback.
    """
    residual = defaultdict(Counter)
    need, chords = Counter(), {}

    def arc(u, v, lo, hi):
        assert 0 <= lo <= hi
        need[u] -= lo
        need[v] += lo
        residual[u][v] += hi-lo

    for u in q.U:
        arc(2*u, 2*u+1, 0 if u in omitted else q.p, q.p)
        for v in q.succ[u]:
            arc(2*u+1, 2*v, 0, q.p)
        stack = [(u, q.a[u], 0)]
        while stack:
            v, mass, count = stack.pop()
            count += int(v not in omitted)
            capacity = mass * q.w[v]
            if count < 2:
                # Subdivide the chord so even singleton paths have a private
                # residual arc with no antiparallel flow.
                aux = -3-len(chords)
                chords[u, v] = (aux, capacity)
                arc(2*v+1, aux, 0 if count else capacity, capacity)
                arc(aux, 2*u, 0, capacity)
                for child, m in q.succ[v].items():
                    stack.append((child, mass*m, count))

    # Route the imbalance through residual capacity by shortest augmenting paths.
    source, sink = -1, -2
    for v, imbalance in need.items():
        if imbalance > 0:
            residual[source][v] = imbalance
        if imbalance < 0:
            residual[v][sink] = -imbalance
    while sum(residual[source].values()):
        queue, prior = deque([source]), {source: None}
        while queue and sink not in prior:
            u = queue.popleft()
            for v, room in residual[u].items():
                if room and v not in prior:
                    prior[v] = u
                    queue.append(v)
        if sink not in prior:
            return None
        path, v = [], sink
        while v != source:
            path.append((prior[v], v))
            v = prior[v]
        delta = min(residual[u][v] for u, v in path)
        for u, v in path:
            residual[u][v] -= delta
            residual[v][u] += delta
    return {(u,v):cap-residual[2*v+1][aux]
            for (u,v), (aux,cap) in chords.items()}


def audit(q, path_flow, charge):
    """Regenerate all paths backwards. Check a packing independently of the cut."""
    load, keys = Counter(), set()
    for end in q.order:
        stack = [((end,), q.w[end])]
        while stack:
            path, limit = stack.pop()
            u = path[0]
            assert (u,end) not in keys
            keys.add((u,end))
            amount = path_flow.get((u,end), 0)
            assert 0 <= amount <= q.a[u]*limit
            for v in path:
                load[v] += amount
            for w, mult in q.pred[u].items():
                stack.append(((w,) + path, mult*limit))
    assert path_flow.keys() <= keys and all(x <= q.p for x in load.values())
    assert q.base + sum(path_flow.values()) == charge


def certify(q, omitted):
    result = pack(q, omitted)
    if result is None:
        return False
    audit(q, result, q.value(omitted))
    return True


def both(g, q, target=None, write=True):
    results = []
    for reverse in (False, True):
        omit, total, width, size = select(q, reverse)
        assert omit <= q.U and total == q.value(omit)
        if write:
            assert total == g.cost(q.full - omit, q.p)
        assert width <= len(q.U)+1 and size <= len(q.U)*(len(q.U)+1)
        if target is None:
            target = total
        assert target == total
        results.append((omit, total, width, size))
    return results


def trees():
    # All Pruefer words of length three, all directions of the four edges.
    for word in product(range(5), repeat=3):
        available, edges = set(range(5)), []
        for i, a in enumerate(word):
            b = min(available - set(word[i:]))
            available.remove(b)
            edges.append((b, a))
        edges.append(tuple(sorted(available)))
        for choice in product((False, True), repeat=4):
            out = {v: [] for v in range(5)}
            for (a, b), flip in zip(edges, choice):
                u, v = (a, b) if flip else (b, a)
                out[u].extend([v]*(1+(u+2*v) % 3))
            g, index, ch = Terms(4), {}, [()]
            g.intern("z")
            while len(index) < 5:
                u = min(v for v in out if v not in index and set(out[v]) <= index.keys())
                index[u] = len(ch)
                ch.append(tuple(index[v] for v in out[u]) or (0,))
            g.roots = set(range(1, 6))
            for i in range(1, 6):
                if not any(i in row for row in ch):
                    g.roots.add(len(ch))
                    ch.append((i,))
            weights = [tuple(4+(u+3*j) % 5 for j in range(len(row)))
                       for u, row in enumerate(ch)]
            for u, row in enumerate(ch[1:], 1):
                actual = g.intern(u, [(j, weights[u][j], v) for j,v in enumerate(row)])
                assert actual == u
            yield g, ch, weights


def exhaustive():
    stats = Counter()
    for g, ch, weights in trees():
        stats['inputs'] += 1
        costs = [(literal(ch, weights, g.roots, s)[0], len(s))
                 for s in subsets(range(1, len(ch)))]
        stats['sets'] += len(costs)
        for p in (7, 31, 103, 4096):
            q = Problem(g, p)
            minimum = min(a+p*n for a,n in costs)
            solutions = both(g, q, minimum)
            assert certify(q, solutions[0][0])
            if p == 31:
                assert q.exact()[1] == minimum
            stats['prices'] += 1
            stats['all_five'] += int(len(q.U) == 5)
            stats['split_merge'] += int(any(len(t)>1 for t in q.pred.values()) and
                                        any(len(t)>1 for t in q.succ.values()))
            stats['parallel'] += int(any(m>1 for t in q.succ.values() for m in t.values()))
            if p == 4096:
                assert q.U == set(range(1, 6))
    assert stats == Counter(inputs=2000, sets=251200, prices=8000, all_five=4588,
                            split_merge=2047, parallel=5441)
    print("oriented trees", sorted(stats.items()))


def doubling():
    # Block cost with two arcs at each step. Avoid expansion even in the oracle.
    for depth, p in [(6,18), (70,128), (500,2**300)]:
        g = Terms()
        v = g.intern("z")
        for _ in range(depth):
            v = g.intern("f", [(0,1,v)]*2)
        g.roots = {v}
        q = Problem(g, p)
        dp = [1-p]
        for i in range(1, depth+1):
            dp.append(min(dp[i-j] + p + 2*((1 << j)-1) for j in range(1, i+1)))
        answers = both(g, q, dp[-1], write=(depth <= 70))
        if depth == 6:
            assert dp[-1] == 47
            for s in subsets(q.U):
                assert certify(q, s) == (q.value(s) == 47)
        assert max(row[2] for row in answers) == {6:2,70:5,500:151}[depth]
        print("forest doubling depth, optimum, maximum pieces", depth,
              dp[-1], max(row[2] for row in answers))


def storage():
    # A lower bound for retaining the full lower envelopes on x >= 0.
    build = run_path(str(here / "oriented.py"))["_table"]
    for k in (32,64,128,256):
        g = Terms()
        v = g.intern("z")
        for _ in range(k+1):
            v = g.intern("f", [(0,1,v)]*2)
        g.roots = {v}
        p, left, count = 2**k, [], 0
        for t in range(1,k+1):
            table = build(1, 2, 2 if t < k else 1, p, left, [])
            count += len(table)
            left = [table]
            if 3*k//4 <= t < k:
                for r in range(3,k//8+1):
                    x = 2**(t-2*r)-2
                    line = next(s for s in reversed(table) if s.start <= x)
                    assert line.slope == 2**(r+1)-2
                    charge = line.cost + x*line.slope
                    assert charge == p + 2**(t-r+2) - 2**(t-2*r+1) - 2*t-2
                    assert charge < 2*p < 2**(2*t-2*r+1) - 2**(t-2*r+1) - 2*t
        assert count == select(Problem(g, p), reverse=True)[3]
        assert count >= (k//4)*(k//8-2)
        assert count == {32:196,64:652,128:2332,256:8764}[k]
        print("doubling sites, total explicit pieces", k, count)


def sample(arcs, n, mult=1, private=False):
    """Literal inputs for topologically numbered directed graphs."""
    g = Terms(4)
    g.intern("z")
    idx, ch, roots = {}, [()], set()
    for i in reversed(range(n)):
        row = tuple(idx[j] for u,j in arcs if u == i for _ in range(mult))
        if private and row:
            ch.append(row)
            row = (len(ch)-1,)
        ch.append(row or (0,))
        idx[i] = len(ch)-1
        roots.add(idx[i])
    for i in range(n):
        if all(v != i for _,v in arcs):
            ch.append((idx[i],))
            roots.add(len(ch)-1)
    prices = [tuple(4 for _ in row) for row in ch]
    for i, row in enumerate(ch[1:], 1):
        actual = g.intern(i, [(0,4,j) for j in row])
        assert actual == i
    g.roots = roots
    return g, ch, prices


def mixed():
    # Alternating side branches on a directed spine. Each internal spine
    # site alternately splits and merges. All non-leaf exits are private.
    for spine in (3,16,40):
        arcs = [(i, i+1) for i in range(spine-1)]
        arcs.extend((spine+i, i) if i%2 else (i, spine+i) for i in range(spine))
        # Relabel side sources first, then the spine, then side sinks.
        vertices = [spine+i for i in range(1,spine,2)] + list(range(spine))
        vertices.extend(spine+i for i in range(0,spine,2))
        arcs = [(vertices.index(i), vertices.index(j)) for i,j in arcs]
        g, ch, weights = sample(arcs, 2*spine, 3, True)
        for p in (257, 2**64):
            q = Problem(g, p)
            assert len(q.U) == 2*spine
            answers = both(g, q, write=(spine==3))
            for omitted, charge, _, _ in answers:
                audit(q, pack(q, omitted), charge)
            if spine == 3:
                assert answers[0][1] == min(literal(ch, weights, g.roots, s)[0]+p*len(s)
                                              for s in subsets(range(1, len(ch))))
            if spine == 40 and p == 2**64:
                assert answers[0][1] == 18446744332312726556
            print("alternating spine, sites, scaled price and optimum", spine, len(q.U),
                  p, answers[0][1])


def ranks():
    from itertools import combinations
    pairs = list(combinations(range(5), 2))
    counts = Counter()
    for mask in range(1 << len(pairs)):
        arcs = [e for i,e in enumerate(pairs) if mask & (1<<i)]
        g, ch, weights = sample(arcs, 5)
        # Enumerate all subsets of D. Private choices separately in mixed().
        full = g.profile()[0]
        lines = [(literal(ch, weights, g.roots, s)[0],len(s)) for s in subsets(full)]
        for p in (21, 65, 2**64):
            q = Problem(g, p)
            omit, cost = cycles(q)
            assert q.value(omit) == g.cost(q.full-omit,p) == cost
            assert cost == min(a+n*p for a,n in lines)
            todo = set(q.U)
            rank = 0
            while todo:
                part = method["_extract"](q, next(iter(todo)), todo)
                rank = max(rank, 1-len(part)+sum(len(q.succ[w]) for w in part))
            counts[rank] += 1
    assert [counts[i] for i in range(7)] == [873,951,705,375,135,30,3]
    print("cycle rank and price counts", sorted(counts.items()))
    # Source of the core on bridges between two vertex-disjoint triangles.
    # Its extra predecessor is outside the core. Also test a single cycle
    # with an incoming tree and two branches of a split.
    fixtures = [(8, [(0,1),(1,2),(1,5),(2,3),(2,4),(3,4),(5,6),(5,7),(6,7)]),
                (6, [(0,1),(1,2),(2,3),(2,4),(3,5),(4,5)])]
    for n, arcs in fixtures:
        g, ch, weights = sample(arcs, n, 2, True)
        for p in (101,251,2**70):
            q = Problem(g, p)
            assert len(q.U) == n
            omitted, amount = cycles(q)
            assert amount == g.cost(q.full-omitted,p)
            assert amount == min(literal(ch,weights,g.roots,s)[0]+p*len(s)
                                 for s in subsets(q.full))
    # Fractional triangle. The private wrapper gives u a second occurrence.
    g = Terms()
    f = lambda a,b: g.intern("f", [(0,1,a),(0,1,b)])
    z = g.intern("z")
    w = f(z,z)
    v = f(w,z)
    u = f(v,w)
    g.roots = {v,u,f(u,z)}
    q = Problem(g,3)
    assert len(q.U) == 3 and set(q.a.values()) == {1} and set(q.w.values()) == {2}
    assert cycles(q)[1] == q.exact()[1] == q.base+8
    assert sum(q.p+q.a[x]*q.w[x] for x in q.U) == 15 < 2*8
    print("cyclic fixtures, fractional triangle checked")


def absorbed():
    # Explicitly change demands after filtering, even beyond the original
    # candidate inequality. Check all choices without a second filter.
    g, _, _ = sample([(0,2),(1,2),(2,3),(2,4)], 5)
    for above in (0, 1):
        q = Problem(g, 32)
        assert len(q.U) == 5
        for v in q.order:
            q.a[v] = above+q.p//q.w[v]
            assert q.a[v]*q.w[v] == q.p + above*q.w[v]
            optimum = min(q.value(s) for s in subsets(q.U))
            assert certify(q, both(g, q, optimum, write=False)[0][0])
        assert not select(q)[0]
    # The first line of the core source sends one extra copy to both
    # successors. The vertex with original demand two hits equality.
    g, _, _ = sample([(0,1),(0,2),(1,2)], 3)
    for p in (12,11):
        q = Problem(g,p)
        root = q.order[0]
        part = method["_Part"](q, {root})
        lines = method["_build"](part, [root])[2][root]
        assert [line.slope for line in lines] == [1,0]
        parts, owner = method["_partition"](q, q.U-{root})
        answers = []
        for line in lines:
            method["_propagate"](q, root, line.slope, owner)
            new = max(owner[v].a[v]*q.w[v] for v in owner)
            assert new == 8+4*line.slope
            assert (new == p) == (line.slope == 1 and p == 12)
            assert (new > p) == (line.slope == 1 and p == 11)
            answers.append(line.cost+method["_optimize"](parts)[1])
        assert cycles(q)[1] == min(answers)+q.base == min(q.value(s) for s in subsets(q.U))
    print("augmented demands: 5 equal, 5 above, cyclic equality, excess and reset checked")


def fans():
    # Triangles with common source or sink, with no other shared sites.
    for n in (2, 16, 128):
        for reverse in (False,True):
            edges = [(a,b) for i in range(n) for a,b in
                     [(0,2*i+1),(0,2*i+2),(2*i+1,2*i+2)]]
            edges = [(2*n-b,2*n-a) for a,b in edges] if reverse else edges
            g, ch, weights = sample(edges, 2*n+1)
            # Every site is an output, sources have one extra incoming use.
            p = 32*n
            q = Problem(g, p)
            assert len(q.U) == 2*n+1
            part, root = method["_choose"](q, method["_core"](q))
            assert (part.pred is q.succ) == reverse
            assert len(part.succ[root]) == 2*n
            assert not method["_core"](method["_Part"](q, q.U-{root}))
            omitted, cost = cycles(q)
            assert cost == q.value(omitted) == g.cost(q.full-omitted,p)
            # With no names these triangle fans are shallow. Certify the
            # optimum by independent enumeration inside each peripheral pair.
            pairwise = []
            for drop in (False,True):
                base = {root} if drop else set()
                total = q.value(base)
                for i in range(n):
                    pair = set(part.order[1+2*i:3+2*i])
                    assert len(pair) == 2 and root not in pair
                    gain = min(q.value(base | s) - q.value(base) for s in subsets(pair))
                    total += gain
                pairwise.append(total)
            assert cost == min(pairwise)
        print("source and sink fans, triangles", n)


def double_reversal():
    arcs = [(0,1),(0,2),(0,3),(1,3),(1,4),(2,4),(1,5),(2,5),(3,5),(4,5)]
    g, ch, weights = sample(arcs,6)
    lines = [(literal(ch,weights,g.roots,s)[0],len(s)) for s in subsets(g.profile()[0])]
    for p in (39,68,2**67):
        q = Problem(g,p)
        assert len(q.U) == 6
        working = q
        for _ in range(2):
            flipped, root = method["_choose"](working,method["_core"](working))
            assert flipped.succ is working.pred
            working = method["_Part"](flipped,set(flipped.order)-{root})
        omitted, optimum = cycles(q)
        assert optimum == min(a+p*t for a,t in lines) == g.cost(q.full-omitted,p)
    print("two successive reversals checked at three prices")


def run():
    double_reversal()
    fans()
    absorbed()
    mixed()
    ranks()
    exhaustive()
    doubling()
    storage()
