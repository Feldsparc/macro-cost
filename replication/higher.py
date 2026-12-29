"""Additional branching-threshold checks, with prices and charges in quarters."""
from itertools import combinations, product
from pathlib import Path
from runpy import run_path

Terms = run_path(str(Path(__file__).with_name("terms.py")))["Terms"]


select = run_path(str(Path(__file__).with_name("placement.py")))["select"]


def compare(g, p, expected):
    for method in ("cutoff", "envelope"):
        names, cost = select(g, p, method)
        assert expected == cost == g.cost(names, p)


def check_paths():
    # Outputs are either sets of unary prefixes, or a ternary tree plus
    # the longest prefix as an output. Enumerate labels without interning.
    for family in ("prefixes", "ternary", "weighted"):
        if family == "prefixes":
            n = 7
            languages = [((), (n,) + subset) for k in range(n)
                         for subset in combinations(range(1, n), k)]
            prices, positions = [6,8,10,12,16,41,2**80], ()
        else:
            n = 5
            languages = [(out, (-1,n)) for out in product(range(1,n+1), repeat=3)]
            prices = [6,8,10,12] if family == "ternary" else [8,12,16,19,21]
            positions = (4,4,4) if family == "ternary" else (4,7,10)
        cases = strict = subsets = 0
        for weighted, (out,roots) in product([False, True], languages):
            weights = [4 + (3*i)%4 if weighted else 4 for i in range(n)]
            g = Terms(unit=4)
            atom = g.intern("z")
            assert atom == 0
            for i, w in enumerate(weights, start=1):
                step = g.intern(i, [(0,w,i-1)])
                assert step == i
            if out:
                root = g.intern("T", [(k,w,v) for k,(w,v) in enumerate(zip(positions,out))])
            g.roots = {root if t == -1 else t for t in roots}
            possible = tuple(range(1,n+1)) + ((-1,) if out else ())
            options = []
            full, _, _ = g.profile()
            for k in range(len(possible)+1):
                for chosen in combinations(possible, k):
                    def inline(t, allow=True):
                        if not t or (allow and t in chosen):
                            return 0
                        if t == -1:
                            return sum(w + inline(v) for w,v in zip(positions, out))
                        return weights[t-1] + inline(t-1)

                    cost = 4*len(roots) + sum(inline(r) for r in roots)
                    cost += sum(inline(v, False) for v in chosen)
                    adjacent = any(i+1 in full and i in full and i not in chosen
                                   and i+1 not in chosen for i in range(1,n))
                    options.append((cost,k,adjacent))
            subsets += len(options)
            for p in prices:
                low = min(c+k*p for c,k,_ in options)
                isolated = min(c+k*p for c,k,a in options if not a)
                names, estimate = g.paths(p)
                assert estimate == low == g.cost(names,p)
                compare(g, p, low)
                if p <= 8:
                    assert low == g.cost(g.choose(p),p)
                if low < isolated:
                    assert p > 8
                    strict += 1
                cases += 1
        print(family, "languages x weights, subsets, prices checked, adjacency essential",
              2*len(languages), subsets, cases, strict)
        assert (subsets, cases, strict) == {"prefixes": (16384,896,241),
                                            "ternary": (16000,1000,36),
                                            "weighted": (16000,1250,144)}[family]

    # Three distinct candidate predecessors merge above a unary center.
    g = Terms()
    center = g.intern("center", [(0,1,g.intern("z"))])
    slots = []
    for label in range(3):
        w = g.intern(label, [(0,1,center)])
        slots.extend([(0,1,w)]*2)
    g.roots.add(g.intern("output", slots))
    names, estimated = g.paths(4)
    # Direct separate pricing by k, the number of retained wrappers.
    # The 6-k copies of the center are either named (5) or expanded (6-k).
    assert estimated == g.cost(names,4) == min(
        7+4*k+(6-k)+min(5,6-k) for k in range(4)) == 18

    g = Terms()
    v = g.intern("z")
    for i in range(1,4):
        v = g.intern("f", [(0,1,v)])
        g.roots.add(v)
    for price in (3,4):
        names, estimate = g.paths(price)
        assert not names and g.cost(names,price) == estimate == 9


def joins_and_depth():
    # A 6-slot root repeats each of three arms twice. Select a private
    # extension in any subset of the arms. The shared center has d=3.
    cases = subsets = 0
    for lengths in product((1,2), repeat=3):
        for unequal in (False,True):
            g = Terms(unit=4)
            atom = g.intern("z")
            center = g.intern("y", [(0,4,atom)])
            tips = []
            # The oracle uses (arm, level) labels, independent of interned ids.
            nodes = [(-1,0)]
            weights = {(-1,0): 4}
            for arm, n in enumerate(lengths):
                v = center
                for level in range(1,n+1):
                    tag = (arm,level)
                    nodes.append(tag)
                    weights[tag] = 4 + ((arm+level)%4 if unequal else 0)
                    v = g.intern(tag, [(0,weights[tag],v)])
                tips.extend([v,v])
            g.roots.add(g.intern("T", [(i,4,v) for i,v in enumerate(tips)]))
            options = []
            for k in range(len(nodes)+1):
                for names in combinations(nodes,k):
                    def slots(arm,level,can_stop=True):
                        if can_stop and (arm,level) in names:
                            return 0
                        if arm == -1:
                            return 4
                        lower = slots(arm,level-1) if level > 1 else slots(-1,0)
                        return weights[arm,level]+lower
                    direct = 28 + 2*sum(slots(i,n) for i,n in enumerate(lengths))
                    options.append((k,direct + sum(slots(i,n,False) for i,n in names)))
            subsets += len(options)
            for p in (12,16,20,24):
                names, price = g.paths(p)
                assert price == min(k*p+s for k,s in options) == g.cost(names,p)
                compare(g, p, price)
                cases += 1
    print("three-predecessor join: unit minimum 18, added cases, subsets", cases, subsets)

    # All unary prefixes. A run of length l ending in a name costs
    # 3+l(l+1)/2 >= 3l. Only the final run saves the binding price.
    g = Terms()
    v = g.intern("z")
    for _ in range(1024):
        v = g.intern("f", [(0,1,v)])
        g.roots.add(v)
    names, estimate = g.paths(3)
    assert g.cost(names,3) == estimate == 4093
    compare(g, 3, estimate)
    print("1024 unary outputs, price 3, path optimum", estimate)



def one_symbol():
    # The fixed K4, with an orientation having a saturated original vertex.
    n = 4
    edges = [(0,1), (1,2), (2,3), (3,0), (0,2), (1,3)]
    N = n + 2*len(edges)
    children = [[] for _ in range(N)]
    for k, (u, v) in enumerate(edges):
        x, y = n + 2*k, n + 2*k + 1
        children[u].append(x)
        children[y] += [x,v]
    indeg = [sum(i in a for a in children) for i in range(N)]
    patterns = counts = width = 0
    Problem = run_path(str(Path(__file__).with_name("branching.py")))["Problem"]
    for r in (2,3,5):
        for mode in ("ordered", "unordered", "weighted", "distinct"):
            labels = list(range(r)) if mode == "ordered" else [0]*r
            prices = [4]*r
            if mode == "weighted":
                labels[0] = 1
                prices[0] = 7
            if mode == "distinct":
                labels = list(range(r))
                prices = [4+i for i in range(r)]
            B = sum(prices)
            for p in (B+1, 2*B, 2*B+1, 3*B+1):
                q = (p - 1)//B
                M = (p+3)//4 + 2
                g = Terms(unit=4)

                def f(args):
                    assert len(args) == r
                    return g.intern("f", zip(labels,prices,args))

                z = g.intern("z")
                tags = []
                t = z
                for _ in range(N):
                    t = f([t] + [z]*(r-1))
                    tags.append(t)
                tail = f([t] + [z]*(r-1))
                ids = {}
                for i in [*range(n, N, 2), *range(n), *range(n+1, N, 2)]:
                    args = [ids[c] for c in children[i]]
                    args += [tags[i]] * (q*(r-1)+1-len(args))
                    while len(args) > r:
                        args[-r:] = [f(args[-r:])]
                    ids[i] = f(args)
                entries = [ids[i] for i in range(N) for _ in range(2-indeg[i])] + tags*M
                root = tail
                for v in reversed(entries):
                    root = f([v,root]+[z]*(r-2))
                g.roots.add(root)
                assert len(g.nodes) == 2+len(entries)+N*(q+1)
                full,d,w = g.profile()
                assert full == set(tags) | set(ids.values()) and len(full) == 2*N
                assert all(d[t] >= M for t in tags)
                assert all(d[v] == 2 and w[v] == q*B for v in ids.values())
                base = g.cost(full,p)
                assert base == 4+B*(len(entries)+1+(q+1)*N)+2*p*N
                delta = p-q*B
                witness = {0} | {n+2*k+int(u == 0) for k,(u,_) in enumerate(edges)}
                problem = Problem(g, p)
                omitted, optimum, current_width = problem.exact()
                width = max(width, current_width)
                assert optimum == base - delta*len(witness) == g.cost(full - omitted, p)
                approx, lower = problem.cover()
                assert lower <= optimum <= problem.value(approx)
                assert problem.value(approx) - problem.base <= problem.limit()*(lower - problem.base)
                choices = [set(), set(ids), witness] + [{i} for i in ids]
                choices += [{i,j} for i in ids for j in children[i]]
                for omit in choices:
                    gain = base - g.cost(full - {ids[i] for i in omit},p)
                    adj = sum(j in omit for i in omit for j in children[i])
                    assert gain <= delta*len(omit)-q*B*adj
                    assert adj or gain == delta*len(omit)
                    assert gain <= 7*delta
                    if omit == witness:
                        assert gain == 7*delta
                    patterns += 1
                counts += 1
    print("one symbol: constructions, fixed costs", counts, patterns)
    assert counts == 48 and patterns == 1776


    assert counts == 48 and width == 3
    print("K4 exact comparisons, maximum induced width", counts, width)


def run():
    check_paths()
    joins_and_depth()
    one_symbol()
