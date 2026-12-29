"""Exact cost, expansion, and structural checks on finite term languages."""
from itertools import combinations, product
from pathlib import Path
from runpy import run_path

Terms = run_path(str(Path(__file__).with_name("terms.py")))["Terms"]


def corpus(rows, indexed, annotated):
    """Reconstruct structure by recursive descent, independently of integer replay."""
    g = Terms()

    def term(cp):
        if cp not in rows:
            return g.intern(("atom", cp))
        tag, parts = rows[cp]
        return g.intern((tag, cp if annotated else None),
                        ((i, 1, term(x)) for i, x in enumerate(parts)))

    for cp in reversed(list(rows)):
        v = term(cp)
        g.roots.add(g.intern(("wrap", cp), [(0, 1, v)]) if indexed else v)
    return g


def oracle(g):
    """All sets of nonconstant names including private nodes and output roots.
    At every use choose locally between a reference and writing the body,
    independently for the given set. Return minimum written field cost by k.
    """
    nodes = [i for i, (_, args) in enumerate(g.nodes) if args]
    best = {}
    for k in range(len(nodes) + 1):
        for choice in combinations(nodes, k):
            def fields(t, named):
                inline = sum(c + fields(u, True) for _, c, u in g.nodes[t][1])
                return min(inline, 0) if named and t in choice else inline
            edges = sum(fields(v, True) for v in g.roots) + sum(fields(v, False) for v in choice)
            best[k] = min(best.get(k, edges), edges)
    return best


def small_trees():
    trees = {1: [("a", ()), ("b", ())]}
    for n in range(2, 5):
        options = [(s, (t,)) for s in ["f", "g"] for t in trees[n-1]]
        for i in range(1, n-1):
            for x, y in product(trees[i], trees[n-1-i]):
                options.append(("b2", (x, y)))
                if x <= y:
                    options.append(("u2", (x, y)))
        trees[n] = options
    return [t for group in trees.values() for t in group]


def build(language, weighted):
    g = Terms(unit=4)

    def walk(t):
        symbol, args = t
        w = {"f": 7, "g": 5, "u2": 6}.get(symbol, 4) if weighted else 4
        return g.intern(symbol, [(0 if symbol == "u2" else i, w, walk(v))
                                 for i, v in enumerate(args)])

    g.roots = {walk(t) for t in language}
    return g


def exhaustive():
    trees = small_trees()
    assert len(set(trees)) == len(trees) == 75
    families = [(x,) for x in trees] + list(combinations(trees, 2))
    cases = options = 0
    for weighted, language in product([False, True], families):
        g = build(language, weighted)
        best = oracle(g)
        options += 2 ** (len(best) - 1)
        full, _, arcs = g.forest(8)
        assert not arcs
        for p in (2, 4, 6, 8):
            optimum = 4 * len(g.roots) + min(s + k*p for k, s in best.items())
            actual = g.cost(g.choose(p), p)
            assert optimum == actual
            if not weighted:
                assert g.cost(g.choose(p, "outer"), p) == actual
            if p >= 4:
                assert 16 * g.cost(full, p) <= (12 + p) * optimum
            cases += 1
    print("small languages", len(families), "name subsets over both weights", options,
          "price/weight cases", cases)


def star(scale=1, expensive_leaves=False, copies=1):
    """Each center has two parents. The root repeats both parents twice."""
    g = Terms(unit=scale)
    positions = []
    for i in range(copies):
        c = g.intern(("c", i))
        y = g.intern("middle", [(0, scale, c)])
        for label in ("left", "right"):
            x = g.intern(label, [(0, (2 * scale - 1 if expensive_leaves else scale), y)])
            for _ in range(2):
                positions.append((len(positions), scale, x))
    g.roots.add(g.intern("list", positions))
    return g


def costs(g, p):
    full, _, _ = g.profile()
    sets = [set(), full] + [g.choose(p, order) for order in ("outer", "inner", "exact")]
    return [g.cost(names, p) for names in sets]


def stress():
    for indexed in (0, 1):
        g = Terms()
        x, y = g.intern("x"), g.intern("y")
        root = g.intern("mixed", [(0, 1, x), (1, 1, y), (1, 1, x)])
        permuted = g.intern("mixed", [(0, 1, x), (1, 1, x), (1, 1, y)])
        assert root == permuted
        other = g.intern("mixed", [(0, 1, y), (1, 1, x), (1, 1, x)])
        assert other != root
        g.roots = {root, other, x} if indexed else {root, other}
        assert g.cost(g.choose(2), 2) == 8 + indexed

    for weighted, scale in [(False, 1), (True, 100)]:
        g = star(scale, weighted, 1000)
        out = costs(g, 2 * scale)
        print("1000 stars, unit", scale, out)
        saving = out[1] - out[-1]
        assert saving == (100000 if weighted else 2000)
        assert out[1] - out[2] == 2000
        assert out[1] - out[3] == scale * 1000
        small = star(scale, weighted)
        assert costs(small, 2*scale)[-1] == scale + min(
            s + 2*scale*k for k,s in oracle(small).items())

    # A nonrecursive depth test, with each unary term also a language root.
    g = Terms()
    v = g.intern("leaf")
    for _ in range(10000):
        v = g.intern("wrap", [(0, 1, v)])
        g.roots.add(v)
    full, gain, arc = g.forest(2)
    low = g.cost(g.choose(2), 2)
    assert len(gain) == 9999 and len(arc) == 9998
    assert low == g.cost(full, 2) - 5000 == 34998
    print("chain", len(g.roots), "eligible", len(gain), "optimum", low)

    # All levels shared below a pair, with a huge symbolic expansion.
    g = Terms()
    v = g.intern("leaf")
    for _ in range(1024):
        v = g.intern("pair", [(0, 1, v), (1, 1, v)])
    g.roots = {v}
    assert g.cost(g.choose(2), 2) == 4095
    print("1024 binary levels, optimum", 4095)

def construction(unordered, cubic):
    """Check all fixed triangle patterns and selected degree-three fixtures."""
    original = ([(0,1), (1,2), (2,3), (3,0), (0,2), (1,3)] if cubic else
                [(0,1), (1,2), (2,0)])
    n = 4 if cubic else 3
    N = n + 2*len(original)
    children = [[] for _ in range(N)]
    for k, (u, v) in enumerate(original):
        x, y = n + 2*k, n + 2*k + 1
        children[u].append(x)
        children[y] += [x, v]
    indeg = [sum(i in a for a in children) for i in range(N)]
    for p in (5, 6, 8, 9, 12, 13):
        # Half-units. Test both signatures, including the unordered syntax.
        g = Terms(unit=2)
        def pair(f, a, b):
            if unordered:
                assert a != b
                return g.intern("and" if f == "V" else "or", [(0, 2, a), (0, 2, b)])
            return g.intern(f, [(0, 2, a), (1, 2, b)])
        z = g.intern("z")
        tag_seed = g.intern("r") if unordered else z
        tail = g.intern("s") if unordered else z
        pad = g.intern("u") if unordered else z
        tags = []
        for i in range(N):
            tags.append(pair("J", tags[-1] if tags else tag_seed, z))
        q = (p - 1) // 4
        copies = (p + 1) // 2 + 2
        ids = {}
        for i in [*range(n, N, 2), *range(n), *range(n+1, N, 2)]:
            args = [ids[c] for c in children[i]]
            if unordered:
                if len(args) <= q:
                    args += [pad] * (q - len(args)) + [tags[i]]
            else:
                args += [tags[i]] * (q + 1 - len(args))
            right = args[-1]
            for child in reversed(args[1:-1]):
                right = pair("I", child, right)
            ids[i] = pair("V", args[0], right)
        entries = [ids[i] for i in range(N) for _ in range(2-indeg[i])] + tags * copies
        root = tail
        for node in reversed(entries):
            root = pair("S", node, root)
        g.roots.add(root)
        assert len(g.nodes) == (4 if unordered else 1) + len(entries) + N*(q+1)
        full, d, w = g.profile()
        assert full == set(tags) | set(ids.values()) and len(full) == 2*N
        assert all(d[t] >= copies for t in tags)
        assert all(d[v] == 2 and w[v] == 4*q for v in ids.values())
        base = g.cost(full, p)
        assert base == 2 + 4*(len(entries) + N*(q+1)) + 2*N*p
        for tag in tags:
            assert g.cost(full - {tag}, p) > base
        delta = p - 4*q
        if cubic:
            masks = [0, (1 << N) - 1] + [1 << i for i in ids]
            masks.extend((1 << i) | (1 << j) for i in ids for j in children[i])
        else:
            masks = range(512)
        for mask in masks:
            omit = {i for i in ids if mask & (1 << i)}
            loss = base - g.cost(full - {ids[i] for i in omit}, p)
            adj = sum(j in omit for i in omit for j in children[i])
            assert loss <= delta * len(omit) - 4*q*adj
            assert adj or loss == delta * len(omit)
            # Each source is a complete graph, with independence number one.
            assert loss <= (len(original) + 1) * delta
        witness = {0} | {n + 2*k + int(u == 0) for k,(u,_) in enumerate(original)}
        assert base - g.cost(full - {ids[i] for i in witness}, p) == len(witness) * delta
    print("K", n, "unordered", unordered, "prices in halves", [5,6,8,9,12,13],
          "patterns", 6*len(masks))


def run(rows):
    exhaustive()
    stress()
    conflicts(6)
    conflicts(8)
    conflicts(12)
    for unordered, cubic in product([False, True], repeat=2):
        construction(unordered, cubic)
    for i, (indexed, annotated) in enumerate([(True, False), (True, True), (False, False)]):
        g = corpus(rows, indexed, annotated)
        result = costs(g, 2)
        direct, full, low = [(21582, 20393, 20245), (21582, 21084, 21030),
                             (13244, 12783, 12723)][i]
        assert result == [direct, full, low, low, low]
        print("corpus", i + 1, "direct/full/outer/inner/exact", result)

def conflicts(price):
    """Enumerate topologically labeled nonempty conflict forests through size six.

    Each index i either ends at an atom or points to an earlier label.
    Use a fresh outer constructor with distinct positions to fill deficits.
    The literal oracle reads these raw labels, never the interned graph.
    """
    graphs = cases = patterns = branched = both = outer_losses = inner_losses = 0
    for n in range(2, 7):
        for parent in product(*(range(-1, i) for i in range(n))):
            indegree = [parent.count(i) for i in range(n)]
            if max(indegree) > 2 or max(indegree) == 0:
                continue
            copies = [2-d for d in indegree]
            graphs += 1
            branched += max(indegree) == 2
            height = []
            for j in parent:
                height.append(1 if j < 0 else height[j] + 1)
            both += max(height) >= 3 and max(indegree) == 2
            for prices in [(4,)*n, tuple(4+(3*i)%4 for i in range(n)),
                           tuple(7-(3*i)%4 for i in range(n))]:
                reference = []
                for mask in range(1 << n):
                    def visible(i):
                        return 0 if i == -1 or mask & (1 << i) else prices[i] + visible(parent[i])
                    total = 4 + sum(c*(4+visible(i)) for i,c in enumerate(copies))
                    total += sum(price+prices[i]+visible(parent[i]) for i in range(n)
                                 if mask & (1 << i))
                    reference.append(total)
                g = Terms(unit=4)
                ids = []
                atom = g.intern("leaf")
                for i, j in enumerate(parent):
                    ids.append(g.intern(i, [(0, prices[i], atom if j < 0 else ids[j])]))
                args = [ids[i] for i in range(n) for _ in range(copies[i])]
                g.roots.add(g.intern("output", [(i, 4, j) for i, j in enumerate(args)]))
                names, estimate = g.paths(price)
                assert estimate == min(reference) == g.cost(names, price)
                if price > 8:
                    cases += 1
                    patterns += len(reference)
                    continue
                full, gains, arcs = g.forest(price)
                assert len(full) == n and len(gains) == sum(w < price for w in prices)
                if price == 8:
                    assert len(arcs) == sum(indegree)
                direct, all_named, outer, inner, exact = costs(g, price)
                assert direct == reference[0] and all_named == reference[-1]
                assert exact == min(reference)
                assert outer >= exact and inner >= exact
                if max(prices) == 4:
                    assert outer == exact
                outer_losses += outer > exact
                inner_losses += inner > exact
                cases += 1
                patterns += len(reference)
    print("conflict forests, branching, branching with height >= 3", graphs, branched, both)
    print("price in quarters, cases, subsets", price, cases, patterns)
    if price <= 8:
        print("outer/inner losses", outer_losses, inner_losses)
