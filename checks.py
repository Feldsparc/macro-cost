"""Small checks for the two examples on page 34. Run via reproduce.py."""
from pathlib import Path
from runpy import run_path


def literal_cost(children, named, price):
    """Count written slots directly, including each definition body once."""
    bodies = [0]  # the atom
    for pair in children:
        bodies.append(sum(1 + (0 if i in named else bodies[i]) for i in pair))
    return 1 + sum(price + bodies[i] for i in named) + (
        0 if len(children) in named else bodies[-1]
    )


def binary():
    # At the boundary the first binary term may be named or inlined.
    tied = [(0, 0), (1, 1)]
    assert literal_cost(tied, {1}, 2) == literal_cost(tied, set(), 2) == 7
    # Nodes 1, 3 and 6 are A, B and C. Node 7 is the only output.
    tree = [(0, 0), (1, 1), (1, 2), (0, 1), (4, 3), (3, 5), (6, 6)]
    nodes = range(1, len(tree) + 1)
    costs = {}
    for mask in range(1 << len(tree)):
        keep = frozenset(i for i in nodes if mask & (1 << (i - 1)))
        costs[keep] = literal_cost(tree, keep, 15)
    winners = [s for s, value in costs.items() if value == min(costs.values())]
    assert len(costs) == 128 and winners == [{3}] and costs[winners[0]] == 44
    start = frozenset((1, 3, 6))
    assert [costs[start] - costs[start - {v}] for v in sorted(start)] == [9, 11, 9]
    assert costs[frozenset((6,))] == 46
    print("Price 2 tie: 7. Price 15: 128 name sets, B alone costs 44, C alone costs 46.")


def prefixes():
    # Minimize over every last block without assuming equal spacing.
    n, price = 288, 18
    best = [0]
    for end in range(1, n + 1):
        best.append(min(best[end - length] + price + length * (length - 1) // 2
                        for length in range(1, end + 1)))
    base = 2 * n + 1
    assert base - price + best[-1] == 2143
    # Strictly profitable merges use the least product, outermost first.
    stops = list(range(n + 1))
    while len(stops) > 2:
        delta, j = min(((b - a) * (c - b) - price, j)
                       for j, (a, b, c) in enumerate(zip(stops, stops[1:], stops[2:]), 1))
        if delta >= 0:
            break
        stops.pop(j)
    assert stops == list(range(0, n + 1, 8))
    assert base - price + 36 * (price + 28) == 2215
    # Compare the original algorithms with both independent calculations.
    rules = run_path(str(Path(__file__).resolve().parent / "replication" / "policy_checks.py"))
    terms = rules["panel"]["Terms"]()
    atom = node = terms.intern("z")
    for _ in range(1, n):
        node = terms.intern("f", [(0, 1, node)])
        terms.roots.add(node)
    terms.roots.add(terms.intern("b", [(0, 1, node), (0, 1, atom)]))
    q = rules["Problem"](terms, price)
    assert q.base == base and len(q.order) == n - 1
    optimum, value = rules["checks"]["select"](q)[:2]
    assert value == 2143
    for drop, step, cost in [(rules["adaptive"](q), 8, 2215), (optimum, 6, 2143)]:
        kept = [i for i, v in enumerate(q.order, 1) if v not in drop]
        assert kept == list(range(step, n, step)) and q.value(drop) == cost
    print("Price 18 prefixes: 36 blocks of eight cost 2215, 48 blocks of six cost 2143.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Please enable assertions.")
    binary()
    prefixes()
