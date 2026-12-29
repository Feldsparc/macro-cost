# The price of a name in a finite term language

When a subtree occurs many times, should you write it out or give it a name?
For a binary constructor with unit argument costs, changing the price of a
definition from **two to three** changes the complexity of finding the
cheapest representation.

**[Read the working paper](replication/paper/article.pdf)** · [LaTeX source](replication/paper/article.tex) · [Extended proofs](replication/paper/supplement/FORESTS.md) · [Replication guide](replication/README.md)

## What changes at the threshold

Let *B* be the cheapest total argument cost of a branching constructor.
At a fixed price *p* ≤ *B*, selecting the optimal names takes linear time
after identical subtrees have been identified. At each fixed rational
price *p* > *B*, the optimization is APX-complete even on one tree over
one branching symbol and one atom, allowing repeated arguments.

Structure can still make exact selection tractable. When the graph of
candidate names is an oriented forest, a direct algorithm uses quadratic
arithmetic work in the number of candidates, plus the graph scan. Its
operation bound is independent of the price. The bit cost depends on
operand lengths.

## Two examples you can run

Seven policies together found every minimum in a panel of 1,170 cases.
Page 34 shows how that success can fail. It also gives a separate
example where locally profitable deletions leave the wrong spacing.

| Example | Policy result | Optimum | What went wrong |
| --- | ---: | ---: | --- |
| One binary output, price 15 | 46 | 44 | Adaptive deletion first removes B, the only name the optimum keeps. Even the best of nine policies costs 46. |
| Unary prefixes, price 18 | 2,215 | 2,143 | Adaptive deletion chooses 36 blocks of length eight. The optimum uses 48 blocks of length six. |

The model measures the cost of exact syntactic expansion. It makes no
prediction about compression in bytes or reading effort. The best general
approximation as prices grow and exact selection at width two remain open
in this work.

## Reproduce the results

From the repository root with CPython 3.9 or later, run

```sh
python3 -IBS reproduce.py --quick
python3 -IBS reproduce.py
```

The quick check prices all 128 possible name sets in the binary example,
checks the price-two tie and compares two independent prefix calculations
with the exact and adaptive algorithms. The full command also runs the
original offline suite from a temporary copy. No installation, network
access or credentials are required. Keep Python assertions enabled.

Use `python3 -IBS reproduce.py --check` to check file hashes alone.
With Tectonic 0.17.0 on the path and its standard resources already cached,
`python3 -IBS reproduce.py --paper` rebuilds the PDF and compares its bytes.
A different TeX cache can change the result. The [manifest](manifest.json)
records file sizes and SHA-256 digests.

## Evidence and attribution

The [claim map](replication/metadata/claims.csv) connects the results to
proofs and executable checks. See the [cost model](replication/paper/supplement/ABOVE.md),
[prior work](replication/paper/supplement/PRIORITY.md) and
[source ledger](replication/metadata/citations.json). Paths in the
paper such as `metadata/disclosure.md` are relative to `replication/`.

This is the fourth working-paper edition and the first software release.
Feldsparc maintains the software. The paper has no personal byline.
OpenAI Codex developed the analysis, software and text with substantial
input from technical reviews. Anthropic Claude and Google Gemini provided
mathematical and editorial criticism. See the
[full contribution record](replication/metadata/disclosure.md),
[software citation](CITATION.cff) and [terms of reuse](NOTICE.md).
No peer-reviewed acceptance is claimed.
