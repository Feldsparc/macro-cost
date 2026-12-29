# Copy costs above the branching threshold

These definitions connect Sections 3 and 4 of the paper to the
supplement's forest recurrence. All counts refer to exact syntactic
expansion. A repeated argument position contributes once per slot.

Start with one body per distinct nonconstant term that has at least
two uses. Count a term that is itself an output as having one use
there. Let D be these named terms and F the cost of the resulting
document. The body weight w(v) counts all argument slots, with their
weights, through private subterms until a name or atom is reached.

If v has m current uses and its body has weight t, omitting v changes
the cost by (m−1)t−p. Omitting further names cannot decrease either
factor. Consequently some optimum retains every name whose initial
change is nonnegative. Fix those names and call the remaining set U.
Write k for its size and H0 = F−pk. H0 includes all output slots,
first copies and the fixed binding charges.

For v in U let d(v) be the initial use count and a(v) = d(v)−1.
For each slot in the body of u reaching a candidate v, draw an arc
from u to v. Let m(u,v) be the multiplicity. For a retained subset
S of U the extra copies satisfy

    y(v) = 0                                      if v belongs to S
    y(v) = a(v) + sum_u m(u,v)y(u)                otherwise
    cost = H0 + p|S| + sum_v w(v)y(v).

Each extra body supplies an additional reference at each exit.
The graph is acyclic, so substitution along the arcs terminates.
Each directed path avoiding S, including each singleton, then contributes
its starting demand times its ending weight, once for every choice of
parallel arcs. This is the path identity used throughout the supplement.
