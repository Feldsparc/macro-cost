"""Exact post-interning selection. Input is a reachable, child-first Terms graph.
Use integer multiples of 1 / graph.unit for both slot and declaration prices.
"""
from fractions import Fraction


def select(graph, price, method="envelope"):
    """Return (chosen names, minimum scaled cost). Do not emit the document."""
    if method not in ("envelope", "cutoff"):
        raise ValueError("expected envelope or cutoff")
    if price <= 0 or any(len(slots) > 1 and sum(c for _, c, _ in slots) < price
                         for _, slots in graph.nodes):
        raise ValueError("price outside the tractable interval")
    full, degree, weight = graph.profile()
    # next_stop skips private paths and also identifies the roots of components.
    # -1 represents a terminal, either an atom or an already fixed name.
    next_stop = [-1] * len(graph.nodes)
    active, previous, distance = [], {}, {-1: 0}
    for i, (_, slots) in enumerate(graph.nodes):
        if i in full and (degree[i] - 1) * weight[i] < price:
            active.append(i)
            previous[i] = []
            j = slots[0][2]
            target = j if j in previous else next_stop[j]
            next_stop[i] = target
            distance[i] = distance[target] + weight[i]
            if target != -1:
                previous[target].append(i)
        elif i not in full and len(slots) == 1:
            j = slots[0][2]
            next_stop[i] = j if j in previous else next_stop[j]
    fixed = full.difference(active)
    value = (len(graph.roots) * graph.unit + price * len(fixed)
             + sum(c for _, slots in graph.nodes for _, c, _ in slots))
    # Summing g_i(w_i) telescopes to the component root objectives.
    if method == "cutoff":
        charges, open_at = _cutoff(active, previous, next_stop, degree, distance, price,
                                   graph.unit)
    else:
        charges, open_at = _envelopes(active, previous, degree, distance, weight, price)
    value += sum(charges.values())
    stop = {-1: 0}
    for i in active:
        upstream_limit = stop[next_stop[i]]
        if distance[i] - upstream_limit >= open_at[i]:
            fixed.add(i)
            stop[i] = distance[i]
        else:
            stop[i] = upstream_limit
    return fixed, value


def _cutoff(order, incoming, successor, degree, dist, price, unit):
    # Only strict downstream stops, with the immediate successor at index zero.
    row, first, threshold = {}, {}, {}
    for i in reversed(order):
        v = successor[i]
        row[i] = []
        while True:
            j = len(row[i]) + 1
            x = dist[i] - dist[v]
            # At the run limit opening is required, even in a tie.
            if ((j + 1)**2 // 4) * unit >= price:
                threshold[i] = x
                break
            amount = (degree[i] - 1) * x
            for child in incoming[i]:
                values = row[child]
                amount += (values[j] if j < len(values) else price) - first[child]
            if amount >= price:
                threshold[i] = x
                break
            row[i].append(amount)
            if v == -1:
                threshold[i] = x + 1  # no stop reaches the cap
                break
            v = successor[v]
        first[i] = row[i][0] if row[i] else price
        for child in incoming[i]:
            del row[child]
    return first, threshold


class _Knot:
    """Slope drop at distance t - key from the current vertex."""
    __slots__ = ("key", "drop", "moment", "alive")

    def __init__(self, drop, moment):
        self.drop = drop
        self.moment = moment
        self.key = Fraction(moment, drop)
        self.alive = True


def _meld(a, b, high):
    """Leftist heap node = (right-spine length, knot, left, right)."""
    if not a or not b:
        return a or b
    if (a[1].key < b[1].key if high else a[1].key > b[1].key):
        a, b = b, a
    left, right = a[2], _meld(a[3], b, high)
    if not left or (right and left[0] < right[0]):
        left, right = right, left
    return (right[0] + 1 if right else 1, a[1], left, right)


class _Breaks:
    """Destructive union. The two queues share the liveness bit of each knot."""
    def __init__(self):
        self.ends = [None, None]
        self.slope = self.moment = 0

    def absorb(self, other):
        for high in (False, True):
            self.ends[high] = _meld(self.ends[high], other.ends[high], high)
        self.slope += other.slope
        self.moment += other.moment

    def add(self, drop, moment):
        entry = _Knot(drop, moment)
        for high in (False, True):
            self.ends[high] = _meld(self.ends[high], (1, entry, None, None), high)
        self.slope += drop
        self.moment += moment

    def end(self, high):
        tree = self.ends[high]
        while tree and not tree[1].alive:
            tree = _meld(tree[2], tree[3], high)
        self.ends[high] = tree
        return tree[1] if tree else None

    def erase(self, entry):
        entry.alive = False
        self.slope -= entry.drop
        self.moment -= entry.moment

    def mass(self, t):
        return t * self.slope - self.moment


def _envelopes(order, incoming, degree, dist, weight, price):
    stacks, first, threshold = {}, {}, {}
    for i in reversed(order):
        t = dist[i]
        pool = _Breaks()
        for child in incoming[i]:
            pool.absorb(stacks.pop(child))
        # Children are already trimmed to this origin. A longest segment
        # extends beyond the new cap iff its endpoint costs more than price.
        linear = degree[i] - 1
        while (end := pool.end(False)):
            room = price - pool.mass(t)
            if linear * (t * end.drop - end.moment) <= room * end.drop:
                break
            linear += end.drop
            pool.erase(end)
        room = price - pool.mass(t)
        threshold[i] = Fraction(room, linear)
        pool.add(linear, t * linear - room)
        # g_i(w_i) = price - tail area. Trim here for the next merge.
        left = t - weight[i]
        while (end := pool.end(True)) and end.key >= left:
            pool.erase(end)
        first[i] = price - pool.mass(left)
        stacks[i] = pool
    return first, threshold
