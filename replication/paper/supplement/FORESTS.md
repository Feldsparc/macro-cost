# Width one and the limits of choosing the next deletion

This is a continuation of [the general copy model](ABOVE.md).
The two sections use the same path identity. The first is constructive.
The second concerns the specific policies below. All computations are
deterministic checks, with no sampling claims. These are exploratory
mathematical results and deterministic falsification tests, including
work begun during design. No prediction is scored as a confirmatory
observation. The structural depth D in these notes is denoted by δ in the
article. Only the headline comparisons appear in the article.
See the [contribution disclosure](../../metadata/disclosure.md).

## Exact selection on an oriented forest

By Lemma 3, choose an optimum retaining every name in D with
(d(v) − 1)w(v) ≥ p, including ties. A different optimum may omit
a tied name, as in the cost-seven example in Section 4. Let H0
include these retained names and the single copies. Of the k
remaining candidates, let S be those retained. Repeated substitution
for the extra copies gives the cost

    H0 + p|S| + sum over unhit paths u...v of a(u) w(v).

Include singletons. For each vertex sequence the number of paths is
the product of arc multiplicities. Use the entire sum with no length
cutoff. Assume the simple undirected support is a forest, with any
orientation. The input may include parallel slots, multiple incoming
and outgoing neighbors and arbitrary admissible binary rationals.

### A prior route to polynomial solvability

On a forest there is at most one vertex sequence for each ordered
endpoint pair. Aggregate over all parallel choices to obtain penalty
C(P) for sequence P. Use nonnegative variables x_v per name and z_P
per path. Minimize p times the sum of x plus the sum of C(P) z_P,
subject to

    sum over v in P of x_v + z_P >= 1.

This relaxation has an integral optimum. Split each v into v− and
v+ joined by one arc v− to v+, linking u+ to v− for each distinct
arc u to v. The split graph is again an oriented forest. A path in
the original visits exactly the chosen split arcs of its vertices.
The directed arc versus path matrix of the forest is a network
matrix. To see the determinant argument, take a reduced node-arc
incidence matrix T of the split forest, deleting one row per tree.
It has determinant ±1 by peeling leaves. Each path column is T^{-1}
times the incidence column for its endpoints. Each square minor of
these columns equals up to sign the determinant after replacing
corresponding columns of T by those endpoint columns, divided by
det T. Every reduced incidence minor is 0 or ±1 by expansion on a
column with at most one entry, or by row dependence if every column
has two. Restrict to split arcs, transpose and append identity columns
for penalties. Total unimodularity persists. With unit right sides a
basic optimum is integral, and entries above one cannot help.

The network-matrix step is the one used for noncrossing tree
multicuts in Golovin, Nagarajan and Singh, SODA 2006, §2, proof of
Lemma 2.1. Our graph is oriented arbitrarily. The splitting step,
factorized penalties and multiplicities express the naming cost.
This observation explains why polynomial solvability alone is a
weak claim. We give a direct quadratic bound next.

**Independent numerical oracle.** A dual path amount lies between
zero and C(P), with total through each vertex at most p. To certify
a proposed S, require equality p at retained sites, full amount at
unhit paths and zero at paths hitting multiple retained sites.
These conditions equate the primal and dual amounts. Put a return
arc for each path from its last plus vertex to its first minus
vertex. Impose the above lower and upper bounds there and on the
forward split arcs. Linking arcs need at most p because all their
traffic also visits their tail's split arc. For prescribed return
flows the forward flows must be exactly their path loads. Sending
each amount along its path is one solution of the balances, and the
difference of two solutions is a circulation on a forest, hence zero.
Equivalently, contract the redundant links and give return arcs
cost −1 and split arcs cost zero. Minimum-cost circulation then
maximizes the total packed amount, as in Costa, Létocart and Roupin
(see PRIORITY.md). In our certificate keep the links, subdivide each
return arc to avoid residual ambiguity on singletons and extract
individual dual values. Independently regenerate all paths backwards,
check all capacities and loads and require equality to the reported
charge including H0. Test feasibility by saturating the imbalances after placing lower
bounds, using breadth-first shortest augmenting paths (Edmonds–Karp), always
sending the full bottleneck. Distances in the residual graph cannot
decrease. Between saturations of the same oriented edge its tail
distance increases by at least two because the reverse edge must be
used. Thus the operation count is polynomial in the graph dimensions
independently of the price. This test takes place only on forests
after the cycle check. The path verifier needs just the graph, chord
amounts and proposed charge. This oracle is
separate from the selection algorithm and runs on small examples.

### A quadratic algorithm using the endpoint products

Root each component at any candidate. Work from children to parent.
Orient the calculation locally so the edge to the parent goes out.
If necessary reverse all directions and swap demand and weight.
This bijects paths preserving each product. A child's message uses
the same units seen across that edge, since a reversed incoming
branch supplies ending weights where the forward calculation would
need them. At a root use the original orientation and a dummy edge
of multiplicity one with outside value zero.

For any pattern inside the cut let A be its variable cost wholly
inside. Let d be the sum of starting demands of unhit inside paths
ending at the vertex at the cut, counting every parallel choice.
If that vertex is retained, d is zero. A crossing path has precisely
one such prefix and one outside continuation. With m parallel arcs
on the cut and x the sum of ending weights over all unhit outside
continuations, the crossing charge is mdx. Hence the message is the
lower envelope of A + mdx on x ≥ 0.

At vertex v in the local orientation let b,c be demand and weight,
I incoming children and J outgoing children. Each child message
already includes its own edge multiplicity. Set

    F(t) = bt + sum over I of f_i(t)
    G(d) = cd + sum over J of f_j(d)
    K = p + sum over all children of f_i(0).

If v is kept, the answer is K. Otherwise fix one pattern per outgoing
child. Let B be the sum of those internal charges and C the sum of
their slopes plus c. All incoming choices have the same argument
C+mx, by the product formula. Paths that use v can enter from just
one incoming branch or start at v. They can leave through just one
outgoing edge or end at v. No path can cross from branch to branch
elsewhere. Thus the best charge for these fixed choices is
B+F(C+mx). On every interval of F its affine part A+dt comes from
actual child choices. The lower envelope of these pieces still gives
F at ties, including zero. No piece optimal only at an isolated point
is needed. Interchanging the two finite minima, for a fixed piece
the minimum of B+dC is G(d). Therefore the sent envelope comprises

    K and the lines A + G(d) + mdx, one per interval of F.

Take x=0 at each root, sum and add H0. Store the realizing child
indices for each proposal. The constant option selects the first
piece for every child. Following these records recovers one optimum
without a uniqueness assumption.

**Cost.** Let M_v count message pieces. F has at most
1+sum over I of (M_i−1) intervals, by union of breakpoints. With the
extra constant option, M_v−1 is at most the size of v's rooted subtree
by induction. Merge each sorted incoming list into the running sorted
union with a linear two-way scan, coalescing equal breakpoints. Merge coordinates
only. Copy no child-index arrays in this step.
Its length stays at most k+1. Sweep the union forwards. The incoming
indices increase weakly and each new interval strictly decreases d.
The outgoing indices at d therefore move only backwards. Even
scanning all children per interval costs O((1+degree(v))k) operations,
including copies of their indices and all pointer advances. Proposed
slopes md arrive strictly decreasing and positive. Append zero last.
Maintain the lower envelope by popping a line if the new intersection
comes at or before the start of its interval. An empty stack restarts
at zero. This removes all previous lines intersected at x≤0. Each proposal is pushed and popped at most once.

The degrees sum to less than 2k for a nonempty forest. Total work and
storage including reconstruction are O(V+E+k²) after interning. The
degree bound refers to distinct neighbors. Count parallel exits
during the linear graph scan. With integer scaling, the line
coefficients are sums of charges and boundary masses of actual
patterns. Each path is described by a subset of arc occurrences in
acyclic order and possibly a singleton vertex. There are at most
exponentially many in graph size. Products of input denominators,
coefficients, their differences and comparison cross-products all
have polynomial bit length. Intersections are ratios of differences,
never recursively multiplied into coefficients. Use unreduced
pairs with positive denominator, comparing by cross multiplication
in constant arithmetic work. The reference uses Fraction for clarity,
including its additional gcd computation. The algorithm is
polynomial in bits. For B bits of scaled data and counts, each
integer operation, rational comparison or reduction costs polynomial
work in B. There is no table indexed by price or multiplicity.
This analysis excludes expansion of written documents.

### Can all the envelopes fit in subquadratic space?

They can require quadratic space when stored explicitly over the
whole nonnegative axis. This is specific to the representation.
Take k a sufficiently large multiple of eight, p=2^k and one
doubling output of depth k+1 with unit slots. Root at the innermost
candidate. For each prefix of t candidates from the outside,
3k/4 ≤ t < k, consider its actual message to the next site.
Every demand is one, every weight two and every multiplicity two.
A run of j omissions costs 2^(j+2)−2j−4 and the outgoing slope
for a trailing run of j is 2^(j+1)−2.

Keep exactly one site, leaving r omissions next to the cut.
The charge at outside argument x is

    p + 2^(t−r+1) + 2^(r+1)(x+2) − 2t − 6 − 2x.

For each 3 ≤ r ≤ k/8 set x=2^(t−2r)−2. The two exponential
terms are equal, uniquely minimizing their sum over the position
of the single retained site since the product is fixed. Their
sum is 2^(t−r+2) < p. The charge is below 2p, ruling out two
or more names. With no name the charge would instead be
2^(2t−2r+1)−2^(t−2r+1)−2t > 2p for large k since 2t−2r≥5k/4.
For k≥32 a multiple of eight this last inequality follows already
from 2^(2t−2r+1)≥2^(5k/4+1) and 2^(t−2r+1)≤2^k.
These strict winners have different slopes and hence occupy
different intervals. There are Ω(k) such intervals at Ω(k) cuts.
They need not all be queried in the final traceback. Checks for
k=32,64,128,256 count 196,652,2332,8764 pieces, respectively.

### Beyond the forest

Consider distinct arcs only for the support. Let r be the largest
cycle rank over its nonempty components (edges minus vertices plus
one in each, zero for empty input). Use the depth D of the structural
recursion below, counting cyclic nodes only, with D=0 for forests.
The same envelope gives a strongly polynomial algorithm for each
fixed D taking O(V+E+(k+1)^D k²) operations. We have D≤r. The price
p is binary and r is not a bound on the number of cyclic components.

First, the path matrix already has a determinant of magnitude two on
a transitive triangle, using the rows of the three two-vertex paths.
With w=f(z,z), v=f(w,z), u=f(v,w), outputs v,u,f(u,z), unit slots
and p=3, all three candidates have demand one and weight two.
Taking half of each and paying half of each singleton costs 7.5
above H0. Keeping any two costs 8, all three cost 9, and omitting
two costs at least 3+4+2=9. Omitting all costs still more. Thus
this relaxation has a genuine gap at width two.

Process components separately. For a connected cyclic input remove
vertices of degree below two repeatedly. The remaining 2-core is
nonempty. It contains every cycle and every path between cycles.
Each component peeled away is a tree with one attachment, since
a second attachment would preserve the intervening path in the core.
Merely guessing whether to keep a feedback vertex is insufficient
for decomposing this cost. An omitted vertex still transmits all
incoming copies to every exit and couples the components. We branch
on the amount transmitted by a source of the core instead.
Choose among sources and sinks of the induced core orientation
one vertex v of largest undirected core degree, breaking ties by
the current topological order. At a sink reverse the entire component
and exchange endpoint factors. This bijects paths of equal charge
for every set of names, even with the adjusted endpoints below.
Reverse the topological order as well. Now v is a source in the
core. It can have predecessors outside the core. Take the tree consisting
of v and all attached trees entering v. The only cut edges leave v.
Compute its root envelope with multiplicity one. For the rest fixed,
the argument of this single message is the sum over all outgoing
edges of the continuation weight at their heads times multiplicity.
The continuations may intersect, which does not matter because we
are adding over paths with distinguished first exits. No path can
reenter this tree.

Enumerate just the exposed lines A+dx of the message, including
the constant that retains v. More explicitly a keep pays p plus
all incoming messages at zero and sends d=0. An incoming piece
A′+dt in F yields A=A′+w(v)d and sends d. Minimize these lines
on the nonnegative axis before branching. Pay A and remove v and
all its incoming trees. Outgoing trees stay in the remainder. Increase the starting demand of every successor u by d times
the multiplicity from v to u. Leave all other weights unchanged.
This adds exactly the crossing path charges for every choice in
the remainder, including the case when u is retained. Avoid a
second candidate filter. Every message proof uses only positive
demands. Values with a(u)w(u)≥p are valid and their keep option
weakly dominates omission. We test five exact threshold increases and five strict ones
against the raw copy recurrence, plus one cyclic source with
exact equality and strict excess at different prices after
propagation and a reset at the next line. Minimize over the independent components
of the remainder and take the best line, using its saved traceback.
For a fixed remainder an exposed line always suffices, including
at zero, so the two minima commute. A path intersects the remaining sites in a contiguous segment,
since each removed tree has a one-way boundary. Iterating the
operation preserves this invariant, even with reversals. An active
endpoint factor therefore sums original prefixes or suffixes through
removed sites, with multiplicities. At a remaining site the incoming
and outgoing factors represent opposite original ends, so their
product contains exactly one scaled weight. Reversal interchanges
their roles but does not multiply scales. Each joining of paths
has a unique decomposition at that cut. The same O(input bits +
k log(2+E)) integer bound holds independently of recursion depth.

Deleting a core vertex on a cycle destroys at least one independent
cycle. Otherwise every incident core edge is a bridge. At least
two core pieces then remain, each containing a cycle. Indeed a
finite acyclic piece would have a leaf other than the possible
attachment, or consist of a single vertex, contradicting minimum
degree two in the core. Thus each child component has strictly
smaller rank in both cases. There are at most k+1 lines, and the
sum of squared component sizes after each choice is at most k².
Define D recursively as zero on a forest and otherwise one plus
the maximum depth of a remaining component for this choice of v
and its entering trees. The topology of the remaining components
does not depend on the selected line. For disconnected input take
the maximum of their depths. This is the depth of this specified
rule, not an optimized graph invariant. Local work at a node of
size t is O(t²). Extract the remaining
components once before branching. Bucket the topological order
by component in one pass and create each induced graph once.
For each line reset outgoing demands from their pre-branch values.
This and combining the returned omissions take O(t) per line. Trace
the source tree only for the winning index. This accounts for the
forest calculation, induced subgraphs and reconstruction. Summing
by recursion depth gives the asserted bound by the geometric sum. In detail the sum of squared
subproblem sizes at depth j is at most k²(k+1)^j and summing through
D costs at most twice the last bound, uniformly in r for k≥1.
Depth-first evaluation needs O(V+E+(D+1)k²) working space, since
only one partition, the tables and the incumbent per level stay live.
Peeling and graph operations use distinct-edge adjacency after
linear multiplicity aggregation. A unicyclic component thus takes
at most cubic work, quadratic if the chosen source has no incoming
trees. Simply taking a global source on the cycle is unjustified.

For example n triangles sharing a single sink, with each outer
edge oriented consistently with that sink, have r=n. For n>1
the rule chooses the common sink of degree 2n, leaving disjoint
edges in one step. The same holds with all directions reversed.
The six checks at n=2,16,128 in both orientations compare exact
selection to conditioning on the hub and enumerating each outer
pair. For fixed hub status no path can traverse two different
pairs, since the hub is a sink or source.

If the hub is the middle vertex of each transitive triangle,
it is neither extreme while a cycle survives. The rule removes
one triangle per level despite feedback vertex number one. A
six-site test at three prices forces two consecutive reversals.

**Rival at width two.** Chains of diamonds have width two, witnessed
by bags containing the two ends of each diamond and one of its middle
vertices. Link the two bags per diamond and chain these pairs through
the shared ends. Each diamond increases r by one. Orient the chain from the first
joint towards the last, with the two arms of every diamond pointing
the same way. Only the two ends are core extremes. Each step
removes one end diamond from the core, so D is also unbounded. Conditioning on an
omitted vertex with two independent incoming interfaces does not fix
the scalar sent through the cut. The proposed two-state branching
therefore fails to classify arbitrary width two. An attempted
subset-sum encoding by generating independent demands and merging
them at a fixed-price site also fails. Minimizing over the shared
stop yields a minimum of affine costs in the total, which is concave
and cannot realize a strict interior penalty minimum. Neither
observation proves hardness or excludes another polynomial algorithm.
This is an XP bound in D, not a fixed-parameter time bound. We
leave general width two with binary prices open.

**Verification.** Enumerate all 1,024 forward edge sets on five
ordered sites at 21, 65 and 2^64 quarters. Use unit slots, distinct
labels, sink atoms, every site as output and one extra private
wrapper per source. Compare all 32 subsets of D by literal writing,
both for selection and emitted readback. Maximum component ranks
zero through six occur in 873, 951, 705, 375, 135, 30 and 3 price
cases. Add two fixtures, a pair of triangles with a source between
bridges and a diamond, both with upstream trees, private exits,
twofold multiplicities and three prices. Also check this method on
the entire 1,170-case panel including the 153 cases rejected by forest
selection. All comparisons agree.

### Computational challenges to the recurrence

* All 125 labeled trees on five sites by Prüfer code, each in 16
  orientations. Before topologically reindexing, use 1+(u+2v mod 3)
  parallel copies on u to v for zero-based labels. All five sites
  are outputs. Give sinks a child atom and sources an additional
  private unary output. Use quarter-unit weights and prices 7, 31,
  103 and 4,096 quarters. Enumerate all 251,200 nonatom name sets,
  including private sites, once and price each at four charges.
  Both rooting orders, emitted costs and one circulation certificate
  per price agree on all 8,000 cases. At 31 quarters partial-sum
  elimination also agrees. The remaining candidates include all
  five sites in 4,588 cases, a split and a merge in 2,047 and
  parallel arcs in 5,441. These categories overlap.
* The previous 1,170-case panel has 1,017 forests, 873 with arcs.
  Check exactly those cases against both rootings and elimination.
  Require rejection on the other 153 using width from the elimination
  run. Also compare both rootings to the nine high-price coded
  Unicode inputs and the eight joined binary trees, including 21,393
  versus covering at 22,389 at price 1,024.
* For a doubling chain to depth d, partition d into gaps between
  named depths, with the atom and output as stops. Each gap j costs
  2(2^j−1) in slots and p for its top stop, then add 1−p for the
  output. Independent segmentation agrees through depth 500 at
  price 2^300, without emitting the large document. At depth six
  check the flow test against every subset of the five candidates.
  At depth 70 and price 128 the minimum is 2,533.

* Add private branching interiors and merges at repeated sites on
  spines of lengths 3, 16 and 40, with one alternating incident branch
  per site and threefold exits. A private site itself cannot be a
  merge by definition. At 257 and 2^64 quarters, the six, 32 and 80
  candidate problems agree with all independently checked dual amounts
  in both rooting orders. Enumerate every nonatom subset on the small
  inputs. Do not unfold the long spines. The biggest charge is
  18,446,744,332,312,726,556 quarters.

## Adaptive deletion on stars and controls on larger trees

All slots cost one. Use one unordered binary constructor f, a
growing supply of atoms and a single output. Compare direct writing,
full sharing, strict outer and inner deletion, first-fit coloring,
simultaneous covering, and adaptive deletion by the greatest strict
saving. Also allow one strict outer deletion pass from the retained
sites of either coloring or covering. Choose a whole solution.

### Small examples

For a=f(z,z), b=f(a,f(a,a)), c=f(b,f(f(z,a),b)), output f(c,c).
At p=15 the candidates have (demand,weight) pairs (3,2),(1,4),(1,6)
and H0=15. The arcs from c go twice to b and once to a, and b
has three exits to a. In order of retained sets empty, a, b, c,
ab, ac, bc, abc the costs are 59,48,44,46,51,49,51,60. Only b
survives at the optimum, confirmed by pricing all 128 subsets of
nonatoms. Removing b first saves 11 against 9 on either other
deletion. Removing a then saves 3, removing c would increase
cost. Adaptive finishes at 46. In policy order above the costs
are 59,60,48,46,49,60,46,48,48.

For comparison let x0=z and xi=f(x(i−1),x(i−1)), output x6.
At price 18 retaining only x3 costs 47, the unique minimum among
64 sets. With ties resolved at the highest index the cheapest
policy costs 55. All 22 strict adaptive histories give either 47
or 55, with both attained. Thus this path alone would be a poor
witness of a tie-independent gap.

### An adaptive loss

Fold a list of entries using f onto a fresh end atom. List
applications are private since only these applications contain
the end atom and their sizes differ. For integer n≥2 set p=2n³.
Build x from an atom by n pairings with a second fixed atom.
Make n parents u_i=f(x,b_i) with distinct fresh atoms and output
a list of n²+1 copies of each. Parent tags separate them from
chain interiors. The distinct chain lengths preclude collisions.
Only x and its parents are candidates.

The first-copy cost is 1+2(n³+3n), using n³+n list applications,
n parents and n chain nodes. Deleting x costs 2n(n−1) in extra
slots versus 2n² for any parent. Adaptive deletes x. Now deleting
a parent adds 2(n+1)n² > p slots. Conditional on keeping x each
parent can profitably be deleted, and conditional on dropping x
none can. These choices cost respectively H0+2p and
H0+np+2n(n−1). This proves an order n loss independent of ties.

### A sharp bound for any in-star

For p≤h there are no candidates and normalized deletion is exact.
Hereafter assume p>h. Consider a component with center x, incoming
leaves i, m_i parallel
arcs from i to x, and no other candidate edges. Allow arbitrary
admissible rational weights, h the least positive arity. All sites
are candidates. Write W=w(x), c=a(x), and g_i=a(i)w(i). Thus
c≥1, sum m_i ≤ c+1 ≤ 2c, W≥h, w(i)≥h and g_i<p. With the center
kept all leaves should be deleted. If adaptive never drops x it
must have deleted every leaf. The last marginal for the center
is then at least p. An optimum without x may restore some leaves.
Compare also with the best solution that omits the center.

If x survives and an optimum omits x, all leaves in that optimum
have charge at least g_i each, and some leaf is retained (otherwise
the final test of x suffices). The variable optimum is then at least p. The excess cost of adaptive
is at most p, so the ratio is at most two. If x is deleted by adaptive, let T
be the leaves already dropped. The center adds

    W (c + sum over T of m_i a(i)) < p

in slots. All remaining leaves then take their independently optimal
actions, paying min(p,g_i+m_i a(i)W). If the optimum also omits x
the only possible excess is on T. The displayed bound makes it
less than p and a discrepancy requires an optimum retaining at
least one such leaf. Again the ratio is at most two.

Now suppose the optimum keeps x but adaptive deletes it. Write
b=(p/h)^(1/3)>1. The displayed inequality covers x and all extra
charges of T by the price p that the optimum pays. For each remaining
leaf g_i ≥ cW by the greedy decision, even on ties. If cW≥p/(2b)
then the cost of each of these leaves is at most p≤2b g_i. Charge
the center and the extra slots on T to the single p as above.
Otherwise leaves with m_i W ≤ b h pay at most (1+b)g_i.
Let j count the remaining leaves with m_i W > b h. Then

    j ≤ (sum m_i)W/(bh) ≤ 2cW/(bh) < p/(b²h) = b.

Each of the j costs at most p. Including the center and all extra
slots on T, the total charged against the single p is less than
(1+j)p ≤ (1+b)p ≤ 2bp. Every other charge is at most 2b times
its g_i. The optimum pays p+sum g_i, so the ratio on variable
costs is at most 2b.
The bound sums over components and adding H0 preserves it. The
single-star example realizes order b for h=2. This is a matching
order on in-stars, including parallel exits. At a general vertex
additional outgoing branches can couple the remaining choices, so
using independent leaf charges there would be invalid. No matching
general upper bound follows. The full-sharing upper bound remains
valid for an adaptive pass begun at full sharing.

Independent small tests use one through three leaves, multiplicities
one or two, incoming demands 1,2,4 and center weights 4,9,25 quarters.
Each leaf index i starts at zero and uses 4+i quarters per slot.
Each leaf is an output. Include the center as a root and also
repeat without that root if total multiplicity is at least two.
This includes c=1 and sum m_i=2. Private unary wrappers supply
the extra leaf uses.
Take one quarter above the maximum standalone slot increment and
twice and four times that maximum. All 4,956 maximal tie histories
at 4,617 price cases obey the cubed inequality on variable costs alone.
In 92 cases tie outcomes differ.

### Reversing a star and the role of arity

When the center points to all leaves, reverse and exchange demands
with weights. Set costs and every deletion saving are unchanged.
The reversed center demand c is w(x)≥1 and bounds the sum of
multiplicities, since each candidate exit costs a distinct slot of
weight at least one. The reversed body weights a(i) are at least
one, even when h is large. The in-star proof with lower bound one
therefore gives 2p^(1/3) at p>h. Use original unscaled rationals.
The inequalities require no integrality of c.

For the binary lower bound take n distinct private chains of n²
binary nodes each (pair a seed with a fixed padding atom each time,
using different seeds and pads for different chains). Use their
ends as leaves of a private binary comb with n−1 internal vertices.
The comb root is x. Output every leaf and n distinct binary wrappers
on x with fresh tags. All collisions are excluded by distinct tags,
chain lengths and the sets of chains in the comb. Leaves have
demand one and weight 2n², the center has demand n−1 and weight
2(n−1). With p=2n³ adaptive drops x first and every leaf now costs
p to delete, so strict deletion stops. Keeping x and dropping the
leaves is optimal by conditioning on x and costs H0+2p. The base
is O(p), and the surviving n names give order p^(1/3) loss.

A uniform O((p/h)^(1/3)) guarantee does not extend to out-stars.
Make all applications n-ary, take chains of n nodes (pad each
step with n−1 copies of the same fresh chain-specific atom), a
single application for x and n wrappers padded with separate tags.
Now h=n, p=n³, w(x)=n and each leaf weight is n². The same strict
first deletion leaves all n names at exact marginal equality.
Again H0=O(p) and the ratio has order n, whereas (p/h)^(1/3)
is n^(2/3). Both constructions are checked for n=3,5,8,16.
All lower bounds in this discussion concern strict adaptive deletion.

### Coupling the losses without a disconnected graph

Take r≥1, n=2r², q=4r³, p=2n³=q², s=p/2, N=4s. Start every
one of q stars at a common t=f(a,b) in place of its original
initial atom. Use distinct padding atoms across stars. Let y0=t
and y_i=f(y_(i−1),c) for 1≤i<N with c fresh. Use one output list
of all parent entries as before, each y_i with i≥1 and an extra
copy of y_(N−1). Every other tag and the terminal are fresh.
The path and chain interiors are separated by the padding atoms
and their lengths. The parent tags are unique outside the list.

Each center has demand n−1 and weight 2n, each parent n² and 2.
Each path site except t has demand one and weight two. The top
path site has two list positions, the others a position and an
incoming edge. The hub t has demand q (q stars and one path)
and weight two. Each singleton contribution is strictly below p.
There are exactly N+q(n+1) candidates with one outgoing edge each
except t. The candidate graph is a tree, including all parallel
counts as one. The base charge is

    H0 = 1 + 2(2N + qn(n²+3)).

Indeed there are N+qn(n²+1) list applications and N+2qn others.
Retain the centers and y_i at multiples of q including zero.
There are N/q complete path blocks with q−1 omissions each.
All omitted parents together add qp. This gives

    H0 + p(2q + N/q) + N(q−1) = O(p^(3/2)).

Until the first deletion in one star, deleting its center adds
at most 2(n+1)(n−1) < 2n² even if t was removed. Each parent
adds 2n². Thus a strict best deletion can never choose a parent
first. It cannot stop with the star intact. Once the center
goes, every parent of that star costs more than p to inline.
These bounds hold independently of other stars and of every
tie choice. The qn parents alone cost qnp, an order n ratio.

For the other choices consider only y1,...,y_(N−1). A run of j
omissions contributes at least j(j+1) slots by the internal paths.

* Direct has a long run. Full and first-fit retain a constant
  fraction, since the path colors alternate. Each costs Ω(s²).
* In either traversal consecutive retained path sites are separated
  by at least s. With a preceding stop at distance d and none
  intervening the next deletion adds 2d slots, counting in the
  direction of traversal. The other side is as yet retained.
  A boundary decision next to t can affect the initial run in
  the reverse pass but cannot change gaps between retained path
  sites. The bounded number of stops leaves an order s run.
* Each path site other than t has initial covering rate at most
  R = sum over 1≤j<L of 2j, plus Lp. Only other path vertices
  can precede it, and its sole continuation ends at t. Each site
  in the middle 2s positions has this rate for sufficiently large
  s, because L=O(√s). Rates do not increase. No path site can
  open before p/R and no opening at t or in a star can freeze
  a path of length at most L through the middle. Hence all
  middle sites open simultaneously by p/R<1. This costs Ω(s²).
* After coloring or covering, in a strict outer pass each initial
  stop throughout the middle except its two innermost positions
  sees another still retained stop within two positions downstream.
  Between successive surviving stops in this interval at distance d,
  the second would cost at most 4d slots to delete. Therefore d≥s/2.
  Again only boundedly many survive and some run costs Ω(s²).

All eight nonadaptive choices thus lose Ω(√p) on this sequence.
The best of all nine has ratio Ω((p/h)^(1/3)), since h=2. The
proof uses simultaneous openings and does not rule out other
approximations. In fact the first section solves every instance
of the construction. At r=1 pruning the coloring is optimal at
591. At r=2 the feasible bound is 237,057, the exact optimum
236,159 and the cheapest policy 436,799.

### Stronger controls and a constructive repair

The stronger comparison changes the conclusion. A strict inner pass
after coloring or covering, repeated adaptive deletions starting at
each, and a modified clock that discards frozen contributions give
the following costs. The last two columns use descending and ascending
index respectively. The last rule is a separate heuristic.

| Price and input | Inner color | Inner cover | Adaptive color | Adaptive cover | Discard ↓ | Discard ↑ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 triangle | 46 | 46 | 46 | 46 | 44 | 44 |
| 18 doubling | 55 | 55 | 55 | 55 | 47 | 47 |
| 16 connected | 591 | 643 | 591 | 595 | 599 | 599 |
| 1024 connected | 638015 | 1137203 | 236159 | 236339 | 244501 | 244481 |

Serializing actual openings while retaining the frozen dual values
cannot resolve the covering tie. Other tight sites stay tight at
the same instant. Each has its positive singleton rate while unhit
and the clock step is zero. Finish the batch even at time one.
Checks use single openings at small sizes and coalesce the provably
zero steps for large sizes. The different rule that forgets frozen
contributions chooses a site with maximum remaining rate R while
R≥p, setting the clock to p/R. The rate maximum is nonincreasing.
No simultaneous-covering guarantee is claimed for that modification.

**Why adaptive postprocessing repairs the connected family.** For
r≥2 (hence n≥8) both initial policies omit every parent,
retain every center and have path gaps O(√s). Indeed all parents
receive color zero, centers one, and the path alternates from zero
at its outer end. The hub sees both colors. Color zero wins because
the path gives it one more site than color one and the n parents of
each star save strictly more together than their center. The hub
alone cannot win. For covering, L>3. Before the first opening in a
given star its center has rate at least n·n²·2n=np from parent-center
paths alone. Each parent has rate at most n²(2+2n+2)=p+4n² even
if the hub is available. Thus the center opens first by time 1/n.
Afterwards a parent has only its singleton left. Its final load is
at most (p+4n²)/n+2n² < p for large n. The center can never be
profitably deleted with those parents absent. A run of L omissions
is impossible after covering. Coloring already leaves stops at most
two apart.

Index the N sites from the outer end through t, then add a free
stop. Put a fictitious stop at position zero. A gap of j ending
at a stop contributes j(j−1) slots. If t is omitted also add
2(q−1) for its surplus demand. Thus deleting a stop merging lengths
a,b costs 2ab slots except at t, where the increment has the extra
2(q−1). Every accepted merge has ab<s. The adaptive rule takes
a minimum increment among the remaining stops whenever it merges.

Each initial gap is O(√s). A newly formed block first reaching
√s from below is shorter than 2√s. Once large it can absorb only
blocks shorter than √s. Suppose it absorbs a block b on a side
with a farther neighbor of size c on that side. Unless the farther
boundary is t, comparing the two possible merges gives c at least
the original large length. Further absorption on that side is
then impossible, since lengths never decrease. If the farther
boundary is t there is only one remaining block on that side,
the free-terminal block. At most two short blocks per side can
therefore follow the first crossing. This also applies to initially
large blocks. Final lengths are O(√s). Conversely each adjacent
pair except possibly the one at t has product at least s, so its
length sum is at least 2√s. The number of blocks is O(1+N/√s).
Their slots and binding costs, the extra hub demand, the stars and
H0 together cost O(p^(3/2)). Since H0 itself has order p^(3/2),
both stronger policies have constant ratio on this family under
every adaptive tie rule. The proof of the nine-way loss does not
extend to them. General worst-case bounds for the repairs are open
beyond inheritance of the respective initial guarantees.

### A one-layer control

The coloring result depends on the precise construction. Give each
parent u a fresh predecessor v=f(u,e) with its own fresh atom e.
In the list replace one copy of u by two copies of v. This preserves
the demand n² of u and gives v demand one and weight two. Each
new v and each center now have color zero. All u and the hub have
color one, since y1 has color zero. The path has one more zero
than one excluding the hub. Color zero's total standalone saving
exceeds color one's by

    qn(2n²−2) + q(p−2n(n−1)) + 2q−2 > 0.

Thus deletion from coloring starts without any centers. Each
retained u would add at least (n²+1)(2+2n)>p slots to delete.
The qn such names force order n loss even after arbitrary strict
deletion. The base increases by 4qn and the earlier feasible
choice adds 4qn more variable slots (two each at v and u). Its
order stays p^(3/2).

The covering calculation is stable under this change. For r≥2,
L>4. Before its center opens, the combined rate through a parent
is at most (n²+1)(2n+4), and through its predecessor at most
2n+6. These bounds are below np, so the center still opens by
time 1/n. The final parent load is at most
(n²+1)((2n+4)/n+2) < p, and the predecessor's load is smaller
by the same estimates. Thus neither opens. Center deletion remains
unprofitable and the gap proof applies unchanged. Only the covering
initialization gives this repair on both constructions. At 1,024
the shifted optimum is 238,207. Adaptive deletion from coloring
costs 438,335 and from covering 238,387. At 16 those three costs
are 655, 657 and 659. These constructed examples give no improved
worst-case guarantee on general inputs.

### Scope of verification

The programs in `replication/` construct inputs from the term
descriptions. At each adaptive step, forward and backward sweeps
over omissions recompute both endpoint masses of all remaining sites.
The marginal slot increase at a remaining site is their product by
concatenation of paths. Check against exhaustive single-deletion tests on small
examples and literal cost on the two tiny languages. For the large
connected test compare two arbitrary root orders and read back both
optimal documents. The two orders can return different optimal
sets. Tests at finite prices cannot certify the limiting statements.

### Why discarding frozen contributions also has limits

The maximum-rate rule has no constant bound. Let K≥2, p=K⁴ and m
a multiple of the integers 2 through K+1. Give each of m right
vertices weight K³ using a private chain of K³ unary applications
on its own atom, including the candidate application. For every
i from 2 through K+1 partition the right vertices into sets of i.
Each set gives a distinct left parent with i unit slots, itself
an output with K additional distinct unary output wrappers. Right
demands are K−1, left demands K. All are candidates. Each length-two
path costs K·K³=p and there are no longer paths. L>2.

When d is the largest remaining group size, every remaining
left parent in this group has rate dp+Kd. Every right vertex has
at most d−1 incoming remaining paths and singleton rate (K−1)K³<p.
Thus all left parents open in decreasing groups, irrespective of
ties. No right site opens at the end. There are m times the sum
of 1/i over the groups, or Θ(m log K), paid names. Keeping the
right side instead costs mp + mK² above the base. The base is
mK³+mK+(2K+1)|left|=O(mp). Hence the ratio is Ω(log p).
This growing-arity example targets the modified heuristic. It
implies no failure of the simultaneous algorithm's dual proof.
Both serial orders are checked at K=2,3,4. This construction tests
a separate clock rule.
