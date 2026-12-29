# Exact macro selection for finite languages

From this directory run `python3 -IBS replay.py` with Python 3.9 or
later and assertions enabled. Alternatively run
`python3 -IBS replication/replay.py` from the parent directory. The
program uses only the standard library, has no random inputs and writes
nothing. It first verifies the source and data digests against
`MANIFEST.sha256`. A successful run exits zero. The headings on each
printed line identify the compared policies or checks.

## Contents

* `terms.py` interns a term by constructor and multiset of
  (position label, integer weight, child index) triples. Arguments
  with the same label are unordered. The integer `unit` scales one
  cost unit. All prices passed to the routines use that same scale.
  `Terms.choose` implements the linear selection rule up to twice the
  unit, with optional traversal policies. `Terms.paths` implements
  the more general recurrence up to the minimum branching cost and
  returns both the names and the optimum. Expansion and pricing use
  `emit` followed by `readback`. Inputs are constructed in child-first
  order with all nodes reachable and fixed constructor costs.
* `checks.py` generates small languages, forests, long paths,
  exponentially shared pairs and the fixed lower-bound fixtures.
  A raw-label cost oracle for the forests is separate from the term
  interner. The other small-language enumerator uses the same interner
  as the decision rule. The printed costs for 1,000 blocks in the
  weighted case are in hundredths.
* `higher.py` enumerates raw unary prefixes and ternary outputs,
  varying prices and slot costs. It also checks selected patterns on
  48 fixed presentations of the one-constructor reduction.
* `replay.py` independently recomputes the three corpus costs by
  propagating copies on a separate graph. In each row the first four
  integers count distinct outputs, full names, eligible omissions and
  adjacent eligible pairs. The last three give direct, full and exact
  costs. The script also prices the small example from the extended
  Kindermann et al. paper and runs the check modules.
* `data/fields.tsv` retains the source code point and decomposition
  field of each row of UnicodeData.txt 17.0.0 with a nonempty
  decomposition field. See `data/UNICODE-LICENSE.txt` for the copyright
  and permission notice. To regenerate from the [official file](https://www.unicode.org/Public/17.0.0/ucd/UnicodeData.txt)
  use `python3 -IBS extract.py UnicodeData.txt | cmp - data/fields.tsv`.
  The extractor verifies the pinned source digest before projecting.
  No network access is needed for replay.

## Reference checks

The 22,800 small-language cases, 6,444 forest cases and 3,146 prefix
or triple cases must match the enumerated optima. In 241, 36 and 144
cases respectively among the three prefix or triple families, requiring
the omitted names to have no immediate adjacency raises the minimum.
All 1,776 selected costs for the single constructor agree with the
proved constraints. The exact corpus costs in the three encodings are
20,245, 21,030 and 12,723. Counts describe finite tests. The universal
claims follow from the proofs in the paper.

## Additional checks in the second edition

* The terms module now charges roots even when Python suppresses
  assertions. Run the replay without optimization. It refuses to
  report verification under either optimization level. The independent
  projection script always checks the Unicode source digest.
* With a reachable graph g and integer price p on its common scale,
  placement.py provides select(g, p, method). Use "cutoff" for the
  consecutive-omission limit or "envelope" for the uniform bound.
  Both return the names and cost. The original paths method remains
  the quadratic reference. The price must be positive and cannot
  exceed the least total cost of a branching application present.
  Input constructors must follow the same label and price schedule
  at every occurrence of a given arity. Only the local price and
  permutation checks are implemented. This is a reference program.
* bounds.py prices literal raw bodies without interning before
  constructing the implementation graphs. The small panel has 1,206
  distinct structures and root sets with two cost schedules each.
  It checks the formula at 34,331 prices across those inputs and
  compares the two selectors and original recurrence in all 16,802
  eligible cases. The witness panel enumerates 12,204 subsets over
  27 families for 21 arity pairs. The script also checks 432 merging
  cases and a 20,000-output chain. At the largest chain price the
  uniform selector alone is run, with a direct formula for the optimum.
  The final tests for the original paths in higher.py now exercise
  both new selectors as well. These are deterministic checks, with
  no performance or distributional interpretation.

* The additional private-parent panel varies arity, fan-out and
  weights on 40 inputs. Of 1,944 strict subsets tested, 952
  duplicate a private parent of an omitted source. Here "private"
  means a subterm with exactly one incoming slot. These are
  synthetic mathematical examples, with no external
  data dependencies. The run-length check covers j from one to
  128, at the exact tie and one quarter below and above it.

## General prices

The new branching.py accepts the same graph and integer prices.
Problem(g, p) contracts the private interiors. Its methods return
omitted candidates. Subtract these from the full set for the actual
names. The color and cover methods give the two guarantees. The
second also returns a dual lower bound including the fixed cost.
The exact method returns omissions, cost and the width obtained
by eliminating vertices. Give it an order of all candidates or use
the default minimum-degree heuristic. Storage grows rapidly with
price and width. Direct writing is priced by a graph pass without
emitting the tree.

The driver branch_tests.py checks all 1,170 price cases against
literal enumeration and the implicit path loads against explicit
paths. Rows give the number of ties with optimum and the maximum
ratio in method order, with a separate count for adaptive deletion.
Best 6 takes the cheapest of direct, full, outer, inner, color and cover. The doubling case omits the direct column.
Widths refer to the candidate graph and reported elimination order.
The frame uses child-first construction with distinct labels for
each slot in the small tests. An additional private fork has two
frontier exits. The earlier 48 one-constructor fixtures in higher.py
now also test elimination and dual bounds.

The pruning-comparisons row uses one additional strict-improvement pass
from outputs toward atoms. The counts give improvements over the
previous best (added), the combined exact count with refined covering
(best), the exact count for refined coloring (color_refined), decreases
from covering (decreases), the refined covering exact count (matches),
the cheaper traversal exact count (pair) and the combined exact count
with both refinements (union). The stars and
chain rows use even prices 8, 16, 32 and 64 and show direct, full,
outer, inner, color, cover, refined cover and exact in that order.
They price disjoint components independently. The minimum positive
arity of the chain alone is two. These two diagnostics were added
after the initial general-price comparison. The last nine rows give
the original method order at higher prices on the Unicode encodings.

## Worst-case comparisons

The main comparison now asserts every entry of the nine rows and
all refined-cover counts. For each input it also prices every omission
set with the reversed copy equation and checks the inner traversal
against greedy propagation in reverse. The prefix rows test Theorem 15
at h=1 and h=2. N includes the final stop. Enumerated positions are
indexed from the outer end. Checks cover exact block costs, the set
of interior sites that open, a lower bound after pruning, the dual
bound and the width-one optimum for u=2. The binary pair rows compare
the two opposed trees in Theorem 14. At all four depths, on each
tree the root-only solution, the covering solution and its dual
bound agree. The smallest pair also runs full elimination.

To check the process-level refusal separately, both
`python3 -IBSO replay.py` and `python3 -IBSOO replay.py` must exit
with status one before checking digests. The ordinary replay tests
both child processes and also compiles
the readback code at levels zero, one and two and checks its answers
and handling of invalid inputs at each level.

The joined trees are checked at depths 3, 4,
6 and 8. At each depth d it tests prices 4·2^d and 8·2^d−1. The
driver checks a feasible three-name upper bound and the quadratic
cost in both directions. Separate assertions cover the block cost
when a pass starts from coloring, the four policy maxima across
Table 3, Table 4, the depth-70 calculation at price 128, the
high-degree cost comparison at 64 and the indexed Unicode comparison
at six.

The additional best-first comparison recomputes costs from every
remaining deletion at each step, preferring the greatest constructor
index on ties. It reports the maximum ratio for the cheaper of two
traversals first, then the adaptive exact count, the number of extra
optima over the six original policies and the adaptive maximum ratio.
The adaptive comparison in Table 4 covers every tested prefix
and binary pair. Ties favor the greatest interning index. The
prefix lines end with the adaptive cost. On the pair lines that
cost follows covering and precedes direct writing. At the two
smallest pair sizes, full marginal recomputation independently
checks the adaptive cost on each tree.

## Third edition

* For a reachable input and common integer price scale use
  `oriented.py` with a `branching.Problem`. Calling `select(problem)`
  returns the omitted set, minimum scaled cost, largest message size
  and total number of message pieces. Retain `problem.full - omitted`.
  The optional `reverse=True` changes the order of component roots.
  The implementation collapses parallel adjacency for cycle detection
  only. A cycle in the undirected candidate graph raises ValueError.
* `forest_checks.py` compares both root orders with literal enumeration
  of all nonatom name sets for 2,000 labeled, oriented five-site
  inputs. It also tests optimality by feasible circulation, including
  every omission set of the five-candidate doubling chain at price
  18. The large doubling check uses a separate gap recurrence.
  For the storage example the code tests the minimizing slopes
  and charges and compares total pieces to the full selector at
  four lengths, from 32 to 256 candidates.
  Document readback is skipped at depth 500 to avoid expansion.
  `branch_tests.py` checks the new selector against the original
  Table 3 and Unicode optima on the applicable graphs, and evaluates
  the joined families under each rooting order.
* `policy_checks.py` enumerates the triangle and the depth-six
  doubling example and follows every tied best deletion on each.
  It constructs stars and the two connected examples with exact
  costs. The two-sweep adaptive rule here is checked against the
  original exhaustive marginal computations below 60 candidates.
  The larger comparison uses these sweeps and the original other
  policies. All nine costs appear in the order printed by replay.
  The original six-policy and seven-policy counts refer only to
  Table 3. The new examples are separate stress tests.

* `oriented.cycles(problem)` returns omissions and the full scaled
  cost for general graphs. Its recursive depth grows with the maximum
  cycle rank of a component. Use it for small rank, with Python's
  recursion limit in mind. It is tested on all 1,170 original cases,
  all 1,024 forward edge sets on five sites at three prices, a
  fractional triangle and attached or bridged cyclic graphs. The
  `mixed` checks use private branches, repeated arcs and alternating
  splits and merges. For larger inputs the code extracts path amounts
  from a feasible circulation and independently checks them backwards.
* The in-star test examines all maximizing tie histories over a small
  parameter grid. The stronger policy controls compare one inner pass
  and adaptive pruning from the two initial solutions. Two additional
  runs discard the load of all previously hit paths and process one
  maximum-rate site at a time. Keeping those loads instead gives
  zero time to other simultaneous events. The small tests serialize
  them and large tests group each zero-time batch.

* The ten threshold and strict-excess tests work directly with augmented
  demands in the reduced problem. They use copy costs and path
  certificates in place of an unchanged original term graph. A cyclic instance separately
  tests equality and strict excess followed by a reset.
  On each Table 3 instance the replay verifies every marginal
  tested by adaptive deletion from full sharing, color and cover.
  The three bipartite tests compare the two orders of the modified
  maximum-rate rule against an explicit feasible solution.

The forest work bound counts intersections as unreduced pairs of
integers with positive denominators, compared by cross-multiplication.
For clarity the reference code uses Python Fraction. Its greatest
common divisor computations take polynomial bit time, and are not
being counted as single elementary arithmetic operations.

* In every cyclic component the algorithm chooses a source or sink
  of maximum core degree among those two classes. At a sink it
  reverses the component and exchanges endpoint factors. The recursion
  depth can be much smaller than cycle rank. Tests use triangles with
  one common sink or source, checking both orientations by conditioning
  on the common vertex. The adaptive checks include out-stars at fixed
  and growing arity at the exact tie and one unit below it. A shifted
  connected family changes the
  first-fit colors while leaving the original parent demands intact.

The six-vertex test also exercises two successive reversals and
checks the result by literal enumeration at three prices.
