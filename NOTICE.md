# Terms and attribution

The [MIT license](LICENSE) covers original software and its documentation.
Other original materials, including the paper, its LaTeX source, diagrams,
proofs and original tables, are offered under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)
to the extent of the contributors’ rights. Credit *The price of a name in
a finite term language*, fourth working-paper edition, link to the
[distribution](https://github.com/Feldsparc/macro-cost) and license,
preserve source notices and identify changes. Third-party rights and
source licenses take precedence. No endorsement is implied.

## Unicode data

[fields.tsv](replication/data/fields.tsv) contains the code point and
decomposition mapping for the 5,914 entries with a nonempty decomposition
field in [UnicodeData.txt, version 17.0.0](https://www.unicode.org/Public/17.0.0/ucd/UnicodeData.txt).
These data are copyright © 1991–2026 Unicode, Inc. and distributed under
the [Unicode License v3](replication/data/UNICODE-LICENSE.txt). Retain
the complete notice when sharing the data. The
[extractor](replication/extract.py) verifies the original file digest.

## Edition and changes

The article PDF, LaTeX, research programs and Unicode files match the
fourth edition. This release adds a public runner, checks of the examples
on page 34 and software citation metadata. It adapts companion links and
the disclosure for this directory layout. The background note now includes
the deterministic flow reference from Section 7.2. In the source ledger,
`venue_*` fields specify the printed edition where they differ from
`paper_*` fields. Entries without a bibliography key give further background.

Feldsparc maintains the software. The [contribution record](replication/metadata/disclosure.md)
describes automated and review-derived contributions. The working paper
has no personal byline. Distribution does not establish human authorship,
peer-reviewed acceptance or clearance for journal submission.
