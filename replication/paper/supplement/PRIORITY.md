# Prior work on directed path costs and tree deletion

* [Golovin, Nagarajan and Singh](https://viswa.engin.umich.edu/wp-content/uploads/sites/169/2014/08/k-multicut1.pdf#page=3),
  SODA 2006, proof of Lemma 2.1. They take “arcs of T” as columns
  and use forward paths for the covering rows. The application
  here uses vertex splitting and includes a variable for each
  unhit-path penalty.
* [Costa, Létocart and Roupin](https://www-lipn.univ-paris13.fr/~letocart/SURVEY.pdf#page=8),
  EJOR 162 (2005), §§4.2.1–2, p. 62, explicitly relate the
  directed-tree problem to a “circulation problem”. Their
  [earlier paper](https://www-lipn.univ-paris13.fr/~letocart/RootedTree.pdf#page=1),
  Operations Research Letters 31 (2003), p. 21, describes the return
  chords with costs “-1 on the added edges”. The rooted greedy
  result has a [priority erratum](https://doi.org/10.1016/j.orl.2005.11.002)
  in vol. 34 (2006), p. 477, crediting Kolen.
  We rely only on the directed-tree reduction and make no claim
  of priority for it, the rooted algorithm or its complexity.
* [Schrijver, A Course in Combinatorial Optimization](https://sites.math.washington.edu/~thomas/teaching/m514_web/SchrijverWBookmarks.pdf#page=146),
  Theorem 8.1 and Exercise 8.19, pp. 134, 146. The determinant
  criterion for total unimodularity uses “0, +1, or −1” and the
  exercise starts with a directed spanning tree. The determinant
  and circulation arguments here are self-contained.
* [Di Summa, Grosso and Locatelli](https://iris.unito.it/bitstream/2318/133531/1/cnpCOR.pdf#page=7),
  Computers & Operations Research 38 (2011). Proposition 2.1
  reduces unweighted tree multicut to critical nodes with general
  pair costs, including hardness at unit node weights (Remark 1).
  For unit connection costs, Properties 3.1 and 4.1 bound their
  dynamic programs by O(n³K²) with unit node weights and O(n⁷) with
  general node weights. The [2012 branch-and-cut paper](https://www.researchgate.net/publication/260319353_Branch_and_cut_algorithms_for_detecting_critical_nodes_in_undirected_graphs)
  uses the undirected formulation (8)–(11). Proposition 1 gives
  clique inequality (32). Both concern connectivity under a deletion
  budget. There is no general pair-cost table in our objective.
* The targeted search also included directed critical nodes,
  directed tree multicuts, ordered-pair reachability and prize-collecting
  tree multicut. [Paudel, Georgiadis and Italiano](https://www.researchgate.net/publication/312077207_Computing_Critical_Nodes_in_Directed_Graphs),
  ALENEX 2017, Theorem 2.2 gives linear work for the single most
  critical vertex under strong connectivity. Every strong component
  here is already trivial. [Hou, Liu and Hou](https://www.sciencedirect.com/science/article/pii/S0304397520303893),
  Theoretical Computer Science 844 (2020), display a constraint per
  unique undirected path with a penalty slack. We use the published
  formulation for comparison only. Directed tree paths, multiplicity
  and rank-one endpoint products together yield the scalar interface.
  We found no prior equivalence covering the full cost model and
  algorithm in these searches. The search is not exhaustive.

With n vertices and m arcs, [Orlin](https://www.math.ubc.ca/~anstee/math523/StronglyPolynomialNetworkFlow.pdf#page=1)
(1993, p. 338, abstract and §5) gives a strongly polynomial bound
O(m log n (m + n log n)) for capacitated minimum-cost flow. With
n=O(k) after contraction and m=O(k²) this gives O(k⁴ log(1+k)).
[Chen et al.](https://arxiv.org/pdf/2203.00671#page=4),
Theorem 1.1, give exact minimum-cost flow on integral data in
m^(1+o(1)) log U log C time with high probability, with U and C
bounding capacities and absolute costs. This full statement applies
to large binary capacities as well. Take C=2 and U=max(2,scaled p)
because each chord crosses a site of capacity p and can be capped
there. Thus their flow step has a bound of k^(2+o(1)) log U for
the explicit chord graph. For the same integral circulation with zero
demands, [van den Brand et al.](https://arxiv.org/pdf/2309.16629#page=4),
Theorem 1.1, give the same time bound deterministically.
The specialized selection algorithm uses
O(k²) arithmetic operations on the candidate forest, independently
of U, with polynomially bounded operand lengths. These different
complexity statements do not imply a bit-time speed comparison.
Neither comparison is a lower bound. The specialized quadratic algorithm
exploits the rank-one product across a cut. An arbitrary table of pair penalties can have
high rank across that cut. A directed multicut with arbitrary pairs
may require a separate bit per pair across a separator in a direct
implementation. The product form permits a complete scalar message
on a tree and a branch over its exposed lines at a core source even
after integrality fails. We infer no general complexity classification
for arbitrary small-width directed cuts.
