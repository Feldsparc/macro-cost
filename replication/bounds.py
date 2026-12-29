"""Independent written-cost and bounded-arity checks. Local integer IDs
identify distinct constructors. The raw oracle has no interning step.
"""
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import subprocess
import sys
from runpy import run_path

HERE = Path(__file__).parent
Terms = run_path(str(HERE / "terms.py"))["Terms"]
select = run_path(str(HERE / "placement.py"))["select"]
UNIT = 4


def subsets(items):
    ids = sorted(items)
    for mask in range(1 << len(ids)):
        yield {i for bit, i in enumerate(ids) if mask & (1 << bit)}


def bound(h, b, p):
    if h > 1:
        return 1 + max(0, (p - h) / (2*h + 2 + Q(1, b)))
    return 1 + max(0, (p - 1) / (4 + Q(1, b)), (2*p - 3) / (8 + Q(1, b)))


def literal(children, weights, roots, named):
    # Write one body per definition and recursively inline every unnamed use.
    copies = [0] * len(children)

    def write(i):
        copies[i] += 1
        return sum(weights[i]) + sum(write(j) for j in children[i] if j and j not in named)

    fixed = sum(write(i) for i in named) + UNIT * len(roots)
    return fixed + sum(write(i) for i in roots if i not in named), copies


def audit_ledger(ch, roots, d, full, named, copies, uniform, h, b):
    missing = full - named
    n = len(missing)
    inside = [0] * len(ch)
    for v in missing:
        for i in ch[v]:
            inside[i] += 1
    sources = {i for i in missing if not inside[i]}
    s = len(sources)
    arcs = sum(inside[i] for i in missing)
    assert arcs >= n - s
    slots = sum(len(ch[i])*copies[i] for i in range(1, len(ch)))
    charge = sum(d[i] - inside[i] + len(ch[i])*copies[i] for i in missing)
    assert all(copies[i] >= d[i] + inside[i] for i in missing)
    assert slots - sum(map(len, ch)) >= h * (n + arcs)
    # A binding may cost less than one. This charge is used only for p > h.
    assert len(roots) + slots + len(named) >= charge + (s + b - 1)//b
    assert charge >= (2*h + 2)*n + (h - 1)*arcs
    assert h > 1 or charge >= 4*n + max(0, n - 2*s)
    assert uniform >= UNIT * (len(roots) + slots)
    return int(any(copies[j] > 1 and d[j] == 1 and set(ch[j]) & sources
                   for j in range(1, len(ch))))


def verify_graph(ch, roots, nonunit, counts):
    ids = range(1, len(ch))
    h, b = min(map(len, ch[1:])), max(map(len, ch[1:]))
    d = [int(i in roots) + sum(row.count(i) for row in ch) for i in range(len(ch))]
    assert all(d)
    full = {i for i in ids if d[i] > 1}
    weights = [tuple(UNIT + ((i + 2*j) % 5 if nonunit else 0)
                     for j in range(len(row))) for i, row in enumerate(ch)]
    points = []
    for named in subsets(ids):
        cost, copies = literal(ch, weights, roots, named)
        points.append((cost, len(named)))
        if named == full:
            base = cost
        if named < full:
            counts[4] += 1
            counts[5] += audit_ledger(ch, roots, d, full, named, copies, cost, h, b)
    counts[0] += 1
    counts[1] += len(points)
    # Build the implementation graph only after the raw oracle finishes.
    g = Terms(UNIT)
    for i, row in enumerate(ch):
        v = g.intern(i, ((j, w, u) for j, (u, w) in enumerate(zip(row, weights[i]))))
        assert v == i
    g.roots = set(roots)
    B = min((sum(row) for row in weights if len(row) > 1), default=None)
    prices = {1, 4, 7, 8, 9, 12, 15, 16, 19, 28, 41, (4*b+2)*UNIT, (4*b+2)*UNIT+1}
    if B is not None:
        prices.update([B-1, B, B+1])
    for p in sorted(prices):
        best = min(fixed + size*p for fixed, size in points)
        counts[2] += 1
        assert Q(base + p*len(full), best) <= bound(h, b, Q(p, UNIT))
        if B is not None and p > B:
            continue
        counts[3] += 1
        counts[6] += int(p == B)
        for chosen, value in (g.paths(p), select(g, p, "cutoff"), select(g, p)):
            assert value == best == g.cost(chosen, p)
            assert literal(ch, weights, roots, chosen)[0] + len(chosen)*p == best


def small():
    # Every nonconstant has a distinct symbol. Enumerate two arities,
    # three bodies, repeated children or one child followed by atoms.
    counts = [0]*7
    graphs = set()
    for h in range(1, 4):
        for b in range(h, 5):
            def rows(i):
                return sorted({row for a in (h, b) for j in range(i)
                               for row in ((j,)*a, (j,) + (0,)*(a-1))})
            for triple in product(*(rows(i) for i in range(1, 4))):
                ch = ((),) + triple
                sources = set(range(1, 4)).difference(*triple)
                for extra in subsets({1, 2, 3} - sources):
                    graphs.add((ch, tuple(sorted(sources | extra))))
    # In the first example an omitted parent duplicates a private parent
    # of another omitted source. The second has two independent components.
    graphs.add((((), (0,), (1,), (2,), (3, 3)), (1, 4)))
    graphs.add((((), (0,), (1,), (0,), (3,), (2, 4, 2, 4)), (1, 3, 5)))
    for ch, roots in sorted(graphs):
        for weighted in (False, True):
            verify_graph(ch, roots, weighted, counts)
    print("raw graphs x weights, subsets, ratio cases, selectors, ledgers, repeated private, finite ties", *counts)
    assert counts == [2412,19360,34331,16802,3068,2,2386]


def witnesses():
    pairs = families = comparisons = subsets_seen = 0
    for b in range(1, 7):
        for h in range(1, b+1):
            pairs += 1
            examples = []
            for second in range(1 + int(h == 1)):
                # The f applications can use one atom and distinct symbols.
                ch = [()] + [(0,)*h for _ in range(b)]
                if second:
                    ch += [(i,) for i in range(1, b+1)]
                ch.append(tuple(range(1 + b*second, 1 + b*(1+second))))
                roots = set(range(1, len(ch)))
                weights = [(UNIT,)*len(row) for row in ch]
                lines = [(literal(ch, weights, roots, named)[0], len(named))
                         for named in subsets(roots)]
                subsets_seen += len(lines)
                full = roots - {len(ch)-1}
                examples.append((literal(ch, weights, roots, full)[0], len(full), lines))
                families += 1
            cross = UNIT * (4*b+2)
            for p in sorted({1, h*UNIT, h*UNIT+1, 8, 13, cross-1, cross, cross+1, 2**80}):
                ratios = [Q(c+k*p, min(a+j*p for a, j in lines)) for c, k, lines in examples]
                assert max(ratios) == bound(h, b, Q(p, UNIT))
                if h == 1 and p == cross:
                    assert ratios[0] == ratios[1]
                comparisons += 1
    assert (pairs,families,subsets_seen,comparisons) == (21,27,12204,180)
    print("arity pairs, witness families, subsets, maximum comparisons", pairs, families,
          subsets_seen, comparisons)


def long_paths():
    # A common tail, then arms with private gaps, multiple entries and
    # simultaneous equal breakpoints. Compare to the quadratic reference.
    count = 0
    for arms, tail, scale, pattern in product((1, 2, 5, 13), (3, 23, 79), (1, 12), range(3)):
        g = Terms(scale)
        end = g.intern("z")
        for i in range(tail):
            end = g.intern(("t", i), [(0, scale + i % 2, end)])
            g.roots.add(end)
        for j in range(arms):
            v = end
            for i in range(16):
                w = scale + [0, i%4, (i + 5*j)%13][pattern]
                v = g.intern((j, i), [(0, w, v)])
                if i % 3 or i == 15:
                    g.roots.add(v)
        for p in (3*scale, 7*scale+1, 20*scale, 61*scale, 190*scale, 2**80):
            old, value = g.paths(p)
            for method in ("cutoff", "envelope"):
                chosen, result = select(g, p, method)
                assert value == result == g.cost(chosen, p)
            count += 1
    g = Terms()
    v = g.intern("a")
    n = 20000
    for i in range(n):
        v = g.intern("f", [(0, 1, v)])
        g.roots.add(v)
    for method in ("cutoff", "envelope"):
        chosen, best = select(g, 3, method)
        assert best == 4*n-3 == g.cost(chosen, 3)
    chosen, direct = select(g, 2**80)
    assert not chosen and direct == n + n*(n+1)//2
    print("merging comparisons, chain length, minima at 3 and 2**80", count, n, best, direct)


def private_parents():
    # b source terms are outputs and are all children of the same private
    # parent. The latter sits below another omitted vertex when it is copied.
    counts = [0]*7
    for b, h, repeat in product(range(2, 7), (1, 2), (2, 3)):
        ch = [()] + [(0,)*h for _ in range(b)]
        ch += [tuple(range(1, b+1)), (b+1,) + (0,)*(h-1), (b+2,)*repeat]
        for nonunit in (False, True):
            verify_graph(ch, tuple(range(1, b+1)) + (b+3,), nonunit, counts)
    print("private parents: inputs, subsets, ratios, selectors, ledgers, repeated private, finite ties",
          *counts)
    assert counts == [40,7936,563,234,1944,952,40]


def cutoff_boundary():
    # j repeated candidate prefixes when p > 1, plus a private top output.
    # Price in quarter units, test just below, at and above the exact tie.
    count = 0
    for j in range(1, 129):
        g = Terms(UNIT)
        v = g.intern("z")
        for _ in range(j+1):
            v = g.intern("f", [(0, UNIT, v)])
            g.roots.add(v)
        pivot = UNIT * ((j+1)**2 // 4)
        raw = UNIT * (j+1)*(j+4)//2
        for p in (pivot-1, pivot, pivot+1):
            for method in ("cutoff", "envelope"):
                names, cost = select(g, p, method)
                assert cost == g.cost(names, p)
                assert bool(names) == (p <= pivot)
                assert (cost < raw, cost == raw) == (p < pivot, p >= pivot)
            count += 1
    print("consecutive omission boundary comparisons", count)


def optimized():
    if not __debug__:
        raise RuntimeError("Optimized checks cannot verify observations")
    for flag in ("-O", "-OO"):
        rejected = subprocess.run(
            [sys.executable, "-IBS", flag, str(HERE / "replay.py")],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        assert rejected.returncode == 1 and not rejected.stdout
        assert b"Verification requires assertions." in rejected.stderr
    # Compile only the digest-verified local source with assertions removed.
    for level in (0, 1, 2):
        scope = {}
        file = HERE / "terms.py"
        exec(compile(file.read_bytes(), str(file), "exec", optimize=level), scope)
        g = scope["Terms"]()
        a = g.intern("a")
        f = g.intern("f", [(0, 1, a)])
        g.roots = {f}
        assert g.cost(set(), 2) == 2
        top = g.intern("g", [(0, 1, f), (0, 1, f)])
        g.roots = {f, top}
        assert g.cost({f}, 2) == 7
        for bad in (lambda: g.readback(([], {}), 2),
                    lambda: g.readback(([f], {f: ("a", ())}), 2),
                    lambda: g.forest(3), lambda: g.paths(3),
                    lambda: select(g, 3)):
            try:
                bad()
            except ValueError:
                continue
            raise AssertionError("invalid graph or price was accepted")
    print("pricing and rejection checks passed at Python optimization levels 0, 1 and 2")


def run():
    optimized()
    small()
    private_parents()
    witnesses()
    cutoff_boundary()
    long_paths()
