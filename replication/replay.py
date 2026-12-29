"""Independent exploratory checks. Python 3.9+ standard library only."""
from hashlib import sha256
from pathlib import Path

DIGEST = "60a833eaebc6739f1eb1065ad85fa84a94927c40aa61ae6af1d428357eafa5a7"


def read_rows():
    data = (Path(__file__).parent / "data/fields.tsv").read_bytes()
    assert sha256(data).hexdigest() == DIGEST
    rows = {}
    for line in data.decode("ascii").splitlines():
        source, raw = line.split("\t")
        label = "canonical"
        if raw.startswith("<"):
            label, _, raw = raw.partition(" ")
        rows[int(source, 16)] = label, tuple(int(x, 16) for x in raw.split())
    assert len(rows) == 5914
    return rows


def graph(rows, indexed, annotated):
    """Build the quotient directly in integer child-first order."""
    ids, children = {}, []
    pending = set(rows)
    code_id = {}

    def intern(label, args):
        key = label, args
        if key not in ids:
            ids[key] = len(children)
            children.append(args)
        return ids[key]

    for _, parts in rows.values():
        for cp in parts:
            if cp not in rows:
                code_id[cp] = intern(("leaf", cp), ())
    while pending:
        ready = [cp for cp in sorted(pending) if all(x in code_id for x in rows[cp][1])]
        assert ready
        for cp in ready:
            label, args = rows[cp]
            code_id[cp] = intern((label, cp if annotated else None),
                                 tuple(code_id[x] for x in args))
        pending.difference_update(ready)
    roots = {intern(("root", cp), (code_id[cp],)) if indexed else code_id[cp]
             for cp in rows}
    return children, roots


def document(children, roots, names):
    """Count written edges by forward propagation of the number of copies."""
    visits = [int(i in roots) for i in range(len(children))]
    total = len(roots) + 2 * len(names)
    for i in reversed(range(len(children))):
        assert visits[i] > 0
        copies = 1 if i in names else visits[i]
        total += copies * len(children[i])
        for j in children[i]:
            visits[j] += copies
    return total


def profile(children, roots):
    refs = [int(i in roots) for i in range(len(children))]
    for args in children:
        for j in args:
            refs[j] += 1
    names = {i for i, args in enumerate(children) if args and refs[i] >= 2}
    fields = []
    for args in children:
        fields.append(len(args) + sum(fields[j] for j in args if j not in names))
    eligible = {i for i in names if (refs[i] - 1) * fields[i] == 1}
    conflicts = sum(j in eligible for i in eligible for j in children[i])
    costs = [document(children, roots, s) for s in (set(), names, names - eligible)]
    return [len(roots), len(names), len(eligible), conflicts] + costs


def source_example():
    # Positions 0..5 denote c, b(c), a(b(c)), x(...), y(...), and s(...).
    children = [(), (0,), (1,), (2,), (2,), (3, 3, 4, 4)]
    options = [{i + 1 for i in range(4) if (1 << i) & mask} for mask in range(16)]
    costs = {tuple(sorted(s)): document(children, {5}, s) for s in options}
    assert (costs[()], costs[(3, 4)], costs[(2,)], min(costs.values())) == (17, 15, 13, 13)
    print("Appendix example, 16 subsets, direct/outer pair/middle/minimum", 17, 15, 13, 13)


def run_pilot():
    rows = read_rows()
    source_example()
    for label, indexed, annotated, expected in [
        ("indexed", True, False, [5914, 510, 148, 0, 21582, 20393, 20245]),
        ("with identities", True, True, [5914, 258, 54, 0, 21582, 21084, 21030]),
        ("unindexed", False, False, [4724, 257, 60, 0, 13244, 12783, 12723]),
    ]:
        observed = profile(*graph(rows, indexed, annotated))
        assert observed == expected
        print(label, observed)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Verification requires assertions. Run python3 -IBS replay.py.")
    base = Path(__file__).parent
    for line in (base / "MANIFEST.sha256").read_text().splitlines():
        claimed, name = line.split("  ", 1)
        digest = sha256((base / name).read_bytes()).hexdigest()
        assert claimed == digest
        print(digest, name)
    run_pilot()
    import runpy
    runpy.run_path(str(Path(__file__).with_name("checks.py")))["run"](read_rows())
    runpy.run_path(str(Path(__file__).with_name("higher.py")))["run"]()
    runpy.run_path(str(base / "bounds.py"))["run"]()
    forest = runpy.run_path(str(base / "forest_checks.py"))
    policies = runpy.run_path(str(base / "policy_checks.py"))
    runpy.run_path(str(base / "branch_tests.py"))["run"](
        read_rows(), forest["both"], forest["cycles"], policies["adaptive"])
    forest["run"]()
    policies["run"]()
