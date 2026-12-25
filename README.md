# cdisc-for-all

CDISC and NCIt content as published, linked, as RDF graphs, for AI and for humans.

**Not a CDISC or NCI product**, and not a normative CDISC artifact: an independent project that reads what CDISC and NCI EVS publish. The content stays under the terms of its publishers ([Content and licences](#content-and-licences)).

The CDISC standards and the NCI Thesaurus are published as separate files, in different formats, connected by codes and names. This repository reads the files, keeps every published value unchanged, and turns the codes and names into links that can be queried and checked.

## Where to start

| You are | Start here |
|---|---|
| Study designer, clinical scientist | [Start page](https://kerfors.github.io/cdisc-for-all/): one page per example test, from the test to its NCIt concept, Biomedical Concept (BC) and Dataset Specializations |
| Standards or metadata specialist | [Link map](https://kerfors.github.io/cdisc-for-all/examples/pages/link_map.html): every link between the source tables. [Link_Check](https://kerfors.github.io/cdisc-for-all/examples/pages/link_check.html): every reference that does not resolve. [Review queries](https://kerfors.github.io/cdisc-for-all/examples/pages/review_queries.html) |
| Developer | [Getting-started notebook](examples/Getting_Started.ipynb), no clone needed. [SPARQL cookbook](examples/cookbook/README.md) |
| User of an AI assistant | [MCP server](mcp/README.md), runs on your own computer |
| AI agent | [`llms.txt`](llms.txt), [`catalog.ttl`](catalog.ttl) (every file, with licence and checksum), [`schema/vocabulary.ttl`](schema/vocabulary.ttl) (every class and property) |
| Anyone who wants all graphs in one file | [GitHub releases](https://github.com/kerfors/cdisc-for-all/releases) |
| Anyone who wants to rebuild or check it | [DESIGN.md](DESIGN.md) |

## What is here

- **base**: one RDF graph per source, in the shape the source publishes. One class per table, one property per published column, one node per row, the cell text unchanged.
- **linked**: the links between the base graphs, the COSMoS export in COSMoS's own model, and **Link_Check**, the report of every reference that does not resolve.

The graphs are the product. The Excel files beside them are views, for reading and checking.

## The rules

1. A value is as its source publishes it.
2. Rows are complete: nothing is left out because we judge it irrelevant.
3. A link rests on a published key, or on a stated rule and is then marked "by rule". The two kinds are in separate graphs.
4. Broken links stay broken: reported in Link_Check, not repaired.
5. Nothing of ours: no classification, no interpretation, no count, no flag.

## What to know before you use it

- **A link does not say what it means.** CDISC and NCI publish keys between their tables, not the meaning of the link. So a link here is named by its two ends and its key or rule. Do not read it as "same as" or "is a kind of". The one exception is where COSMoS itself names the relationship (`predicate_term`). [Why](DESIGN.md#why-the-links-have-no-names)
- **Some references stay as text**, such as LOINC codes, because there is no table here to link to. [The list](DESIGN.md#what-stays-as-text)
- **The sign-in sources are not published here.** The graphs of the SDTMIG and the SDTM Model, and the links to and from them, are built locally by each user.
- **The IRIs are identifiers, not web addresses**, and are stable only within a release. This is not a general RDF representation of the CDISC standards.

## Sources

| Source | Publisher | Access |
|---|---|---|
| COSMoS Biomedical Concepts and SDTM Dataset Specializations, latest export (Package 20) | CDISC | public |
| SDTM Controlled Terminology 2026-09-25 | CDISC, via NCI EVS | public |
| NCI Thesaurus, FLAT file, release 26.09d | NCI EVS | public |
| NCIt code to CUI map | NCI EVS | public |
| Approved Non-Standard Variable Registry 2026-04-03 | CDISC | public |
| SDTMIG v3.4 variable table, and Appendix D (variable-naming fragments) | CDISC | cdisc.org sign-in |
| SDTM v2.0 variable table | CDISC | cdisc.org sign-in |

SDTM CT is carried in full. NCIt is carried for the concepts that the other sources use, with all their ancestors. COSMoS is carried as its latest export only. Versions, files and SHA-256 are in [`Reference_Versions.json`](Reference_Versions.json); the exact scope, and what in the published files depends on the sign-in sources, is in [DESIGN.md](DESIGN.md#scope).

## Planned

What is planned is in [PLANNED.md](PLANNED.md), looser ideas are in [IDEAS.md](IDEAS.md), and what has changed is in [CHANGES.md](CHANGES.md). Questions and comments: [GitHub issues](https://github.com/kerfors/cdisc-for-all/issues).

## Content and licences

The code, the schema and the documentation written for this repository are under the MIT licence ([LICENSE](LICENSE)). The content generated from the sources stays under the terms of its publishers:

- NCI Thesaurus: Creative Commons Attribution 4.0 International (CC BY 4.0), [NCI Thesaurus Terms of Use](https://evs.nci.nih.gov/ftp1/NCI_Thesaurus/ThesaurusTermsofUse.htm). The NCIt content here is derived from the NCI Thesaurus, produced by NCI Enterprise Vocabulary Services; "NCI Thesaurus" is a trademark of the National Cancer Institute.
- COSMoS: MIT licence, Copyright CDISC ([cdisc-org/COSMoS](https://github.com/cdisc-org/COSMoS)).
- SDTM Controlled Terminology and the Non-Standard Variable Registry: the terms of CDISC and NCI EVS.
- SDTMIG, SDTMIG Appendix D and SDTM Model: downloaded with a cdisc.org sign-in. The files, their graphs and views, and the links and Link_Check results that touch them (the `-signin` files) are not in this repository.
