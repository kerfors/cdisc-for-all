# cdisc-for-all

CDISC and NCIt content as published, linked, as RDF graphs — for AI and for humans.

**Not a CDISC or NCI product**, and not a normative CDISC artifact: an independent project that reads what CDISC and NCI EVS publish. The content stays under the terms of its publishers ([Content and licences](#content-and-licences)).

The CDISC standards and the NCI Thesaurus are published as separate files, in different formats, linked by codes and names. This repository reads them as they are, keeps every published value unchanged, and makes the links between them explicit and checkable. Nothing of ours is added: no classification, no interpretation, no counts.

Every published key from one table to another is a link where it resolves, and is listed in Link_Check where it does not. A reference that a source gives only as a name is a link where a stated rule finds its row; a name without a row is listed in Link_Check too, unless the rule states why it is not. What is not linked is under [What stays as text](#what-stays-as-text). Within the scope below; links to and from the sign-in sources (SDTMIG, SDTMIG Appendix D, SDTM Model) are built locally, not published.

**Status (2026-12-25):** the base graphs of all eight sources are built (SDTMIG, SDTMIG Appendix D and SDTM Model locally only); the linked layer has the published-key links, the links by rule (the general-name ones also as an SSSOM mapping set, with one neutral predicate), the COSMoS model graph and Link_Check. Links are named by their ends and their key or rule, not by a meaning; the one exception is a name that COSMoS itself gives (see [The rules](#the-rules)). `examples/` has the test concept pages of 18 tests (lab tests, Weight, and tests from the IS, EG, RE, MB and GF domains), the link map, the Link_Check page, the SPARQL cookbook and review queries, a getting-started notebook, and `mcp/` a server for AI assistants. Changes are logged in [CHANGES.md](CHANGES.md); planned items are under [Planned](#planned), two of them in detail in [PLANNED.md](PLANNED.md).

## Where to start

| You are | Start here | What you get |
|---|---|---|
| Study designer, clinical scientist | [Start page](https://kerfors.github.io/cdisc-for-all/) | One page per example test: the test, its NCIt concept, the COSMoS BC, its DECs, the Specializations and the CT terms they bind |
| Standards or metadata specialist | [Link map](https://kerfors.github.io/cdisc-for-all/examples/pages/link_map.html) | Every link between the source tables as stated, with its Link_Check rows |
| Developer | [`examples/Getting_Started.ipynb`](examples/Getting_Started.ipynb) | The published graphs in Oxigraph, no clone, and Glucose one hop at a time |
| AI assistant (MCP) | [`mcp/cdisc_for_all_mcp.py`](mcp/cdisc_for_all_mcp.py) | The published graphs behind six tools: find a test, search for a text, its test concept graph, its Dataset Specializations with the values they set, describe an IRI, read-only SPARQL |
| AI agent | [`llms.txt`](llms.txt), [`catalog.ttl`](catalog.ttl), [`schema/vocabulary.ttl`](schema/vocabulary.ttl) | What is here and the rules to keep; DCAT + VoID with every file, licence, checksum and linkset; what each class and property means |
| Anyone who wants every published graph in one file | [GitHub releases](https://github.com/kerfors/cdisc-for-all/releases) | One .tar.gz per release tag: the published graphs, `catalog.ttl` with the SHA-256 of each, `LICENSE` |
| Anyone rebuilding | [Layout](#layout) and the notebooks in `base/` and `linked/` | The build, source by source |

Details of each are under [Using it](#using-it-the-test-concept-graph).

## Two layers

- **base** — one reader per source. It writes the source as an RDF graph in the shape the source publishes: one class per table, one property per published column, one node per row, every non-empty cell as a literal with its text unchanged. Its only selection is the scope (below). Beside each graph, an Excel view of the same table, generated from the graph: it is how the graph is shown to be lossless against the source (below), and a way to read the table; the graph is the content.
- **linked** — reads only the base graphs, plus pinned rule documents (COSMoS's own LinkML model). It makes the links between the sources, restates the COSMoS export in COSMoS's authored model, and reports every reference that does not resolve in Link_Check: the SHACL validation report as an RDF graph (`link-check.ttl`), with `Link_Check.xlsx` as its view, for reading and for the conversation with CDISC. Only published content, nothing derived: every value comes from a base graph unchanged, a link rests on a published key or on a stated rule, and a view only reshapes published facts losslessly.

Beside the two layers, and generated from them or from the schema: the vocabulary of every class and property (`schema/vocabulary.ttl`), the catalogue of every graph and file (`catalog.ttl`, with `llms.txt` as its guide), and the ways to use the graphs (`examples/`: the test concept graph, review queries, notebooks and pages; `mcp/`: a server for AI assistants). What is published is RDF: the base graphs, the link graphs, the COSMoS model graph and the Link_Check report graph. There are no files made for one consumer, such as an Excel file per observation class: a consumer queries the graphs, with SPARQL, through the MCP server, or on the pages generated from them. The Excel files are views on top of the graphs, for reading and checking, not a format to build on: the view of each base graph and the view of Link_Check.

## The rules

1. A value is as its source publishes it: no rewording, no filtering, no choosing. Source column names are kept.
2. Rows are complete: nothing is left out because we judge it irrelevant.
3. A link is a published key. Where a link rests on a naming rule, it is marked "by rule" and the rule is stated. Published-key links and by-rule links are kept in separate named graphs. The links whose rule matches a general name are also given as an SSSOM mapping set, with one neutral predicate and the part of the rule that matched on each row.
4. Broken links stay broken. They are reported in Link_Check, not repaired. A link to a row that carries a marker its source publishes is kept and reported in Link_Check too: COSMoS marks a retired BC with "[RETIRED]" at the end of its bc_short_name, and every Dataset Specialization row linked to such a BC is listed (the marker is COSMoS's, not ours; the rows and the link stay).
5. Nothing of ours: no position, no classification, no count, no flag.

**Why the links have no names.** CDISC and NCI EVS publish keys between their tables, but not what a link means. COSMoS, for example, describes the bc_id of a Dataset Specialization as "Biomedical Concept identifier foreign key", not as "specializes" or "is a kind of". So a link here is named by its two ends and its key or rule ("cosmos dataset specialization to biomedical concept"), and its description says only that. A name that says what a link means would be our interpretation, passed on as if the source had said it. Where a publisher describes a link column, its text is in `schema/vocabulary.ttl`, verbatim, with its source; COSMoS also names the relationship on each relationship row (`predicate_term`, `linking_phrase`), and those cells are in the base graph as published. There the name is CDISC's own, so the link from the row to its object also carries it: each such link has a second one with the `predicate_term` as its property, such as IS_SPECIMEN_TESTED_IN from LBSPEC to LBTESTCD. For the same reason the SSSOM mapping set uses one predicate of this project, `cfa_links:matchedByStatedRule` ("matched by stated rule"), and no SKOS mapping predicate: skos:exactMatch or skos:broadMatch would claim a sameness or a broader meaning that the sources do not state. Named relations are interpretation. They are planned in a separate repository, each one marked as interpretation and pointing back to the link here that it rests on.

Content and shape are different things. A view that shows the same published facts in another shape (the inverse of a published link) is allowed when it is lossless, adds no value of ours, and states its rule.

## How it is checked

- One LinkML schema describes the base graphs and the links. SHACL shapes are generated from it: structural shapes must pass; link shapes report every reference that does not resolve, and that report is Link_Check, published as a graph: one `sh:ValidationResult` per row, with an IRI (`check/<link shape>/<row>`), the link column as `sh:resultPath` and the reason as a second `sh:resultMessage`.
- Each graph has a content hash: SHA-256 of its canonical N-Triples (RDFC-1.0; the graphs have no blank nodes). Each Excel sheet has a text hash of the sheet read back as text.
- A base graph is lossless when its Excel view, sorted by key, has the same text hash as the source table read as text.
- Each base graph is cross-checked against rdf-tabular, the reference CSVW implementation, converting the published files: the same graph.
- `checks/release_check.py` compares each pin in `Reference_Versions.json` with what its publisher publishes now (COSMoS main branch, the EVS files and ReadMe, the NSV Registry page), and each pinned publisher document (the EVS SDTM Terminology.xls and NCIt ReadMe.txt that the descriptions are read from), and reports per source and document: current, newer release, or check by hand (the cdisc.org sign-in sources). It reports only; a pin is moved by a decision and a rebuild.
- CI (`.github/workflows/ci.yml`, on every push and pull request) checks the published files only, since the sign-in graphs are not in the repository: `checks/ci_check.py` (every file in `catalog.ttl` has its SHA-256; each published base graph conforms to its structural SHACL; the link shapes over the published graphs give the results `link-check.ttl` publishes, except for the links from COSMoS to the NSV Registry, which depend on the sign-in links) and `examples/cookbook/run.py`.

## Sources

Every pin is in [`Reference_Versions.json`](Reference_Versions.json): version, file, and SHA-256. A reader stops if a source file differs from its pin. A release is one git tag per pin set, named `ct-<SDTM CT date>_cosmos-r<COSMoS package>` (with `.2`, `.3` if another pin moves or is added while these two stay); the catalogue's `dcat:version` lists the whole pin set. Each tag from `ct-2026-09-25_cosmos-r19.2` on has a [GitHub release](https://github.com/kerfors/cdisc-for-all/releases) with one download, `cdisc-for-all_<tag>.tar.gz`: the published graphs of the tag (every RDF file and the SSSOM file that `catalog.ttl` lists), `catalog.ttl` with the SHA-256 of each, and `LICENSE`; no Excel views and no sign-in content. CI builds it from the tagged commit with `checks/make_download.py`, reproducibly, and attaches its SHA-256 (`SHA256SUMS`).

| Source | Publisher | Access |
|---|---|---|
| COSMoS Biomedical Concepts and SDTM Dataset Specializations (latest export, Package 20) | CDISC | public (github.com/cdisc-org/COSMoS, `export/`) |
| SDTM Controlled Terminology 2026-09-25 | CDISC, via NCI EVS | public |
| NCI Thesaurus, FLAT file, release 26.09d (built 2026-09-29) | NCI EVS | public |
| NCIt code to CUI map (no release; pinned by date and SHA-256) | NCI EVS | public |
| Approved Non-Standard Variable Registry 2026-04-03 | CDISC | public |
| SDTMIG v3.4 variable table | CDISC | cdisc.org sign-in |
| SDTMIG v3.4 Appendix D, CDISC Variable-naming Fragments (the table in the SDTMIG v3.4 PDF) | CDISC | cdisc.org sign-in |
| SDTM v2.0 variable table | CDISC | cdisc.org sign-in |

**Scope.** SDTM CT is carried in full: every codelist row and every term row of the file. NCIt is not carried in full: it is carried for the concepts of the SDTM CT codelists and terms, the COSMoS concepts and the SDTM Model variable concepts, with all their ancestors. COSMoS is carried as its latest export only (the `_latest` files of `export/`), not the archived packages.

**What depends on the sign-in sources.** Three published files are shaped by the SDTMIG or SDTM Model graphs: the scope of `ncit-flat.ttl` (it includes the SDTM Model variable concepts); the links by rule from COSMoS to the NSV Registry in `by-rule.ttl` (made only where a row has no SDTMIG or SDTM Model link); and, through those links, which results `link-check.ttl` (and its view `Link_Check.xlsx`) lists for them. Without a cdisc.org sign-in these files cannot be rebuilt exactly; the published files are as built, with their inputs and hashes in Provenance.

## What stays as text

Every published value is in the base graphs, also when nothing links from it. The main cells that refer to something and have no link:

- **No table here to link to.** LOINC codes (COSMoS `code`, and the values of LBLOINC and MBLOINC; cookbook recipe 17 shows them side by side), and names of external dictionaries and standards, such as MedDRA and ISO 8601. COSMoS `subset_codelist` names a subset that the export has no table for; its values are in `value_list`, which is linked.
- **No codelist published.** COSMoS `data_type` of a Data Element Concept (see [PLANNED.md](PLANNED.md)).
- **The same fact is already linked by code.** Instrument names in COSMoS `bc_categories`: an instrument is reached by its codes (cookbook recipe 16). `concept in subset` of NCIt names the codelists of a term; SDTM CT gives them as codes. It also names subsets outside the scope.
- **About submission, not used here.** COSMoS `origin_type` and `origin_source`.

## Identifiers

IRIs are in the namespace `https://kerfors.github.io/cdisc-for-all/` and are made by rule from the published table, column and key (percent-encoded). They are identifiers for this repository's own use: not dereferenceable (the namespace is also the GitHub Pages address of this repository, which serves the files of main as they are; no IRI under def/, id/, link/ or rule/ is a file there), and stable only within a pin. NCIt concepts keep NCI's own IRIs. This is not a general RDF representation of the CDISC standards.

## Using it: the test concept graph

`examples/test_concept.py` takes the C-code of an SDTM CT test term and writes the test concept graph (a SPARQL CONSTRUCT over the graphs, `examples/test_concept_graph.rq`) and a page to read it: the test terms and their NCIt concept; the COSMoS BC if one has that concept, and the BC of a Dataset Specialization whose --TESTCD row assigns the test (published keys; the test row is the --TESTCD row, whose sdtm_variable is the domain followed by TESTCD), so that WEIGHT reaches Body Weight, where COSMoS puts the Specialization WEIGHT, and not only Weight, the BC of its NCIt concept; the Data Element Concepts of those BCs, the CT terms Dataset Specializations bind to them, and the Specializations, if they have any. Every triple is a triple of the graphs.

    python3 -m venv ~/venvs/cdisc-for-all
    ~/venvs/cdisc-for-all/bin/pip install -r requirements.txt
    ~/venvs/cdisc-for-all/bin/python examples/test_concept.py C105585 C64853

`test_concept.py` needs the full `requirements.txt` (it writes the page with the link specs, which use linkml); the getting-started notebook below needs only pyoxigraph and pandas.

Start page, for study designers: [https://kerfors.github.io/cdisc-for-all/](https://kerfors.github.io/cdisc-for-all/) (`index.html`). Pages for ten lab tests, Weight, and seven tests from the IS, EG, RE, MB and GF domains, to open in a browser: [https://kerfors.github.io/cdisc-for-all/examples/pages/](https://kerfors.github.io/cdisc-for-all/examples/pages/) (source in [`examples/pages/`](examples/pages/README.md)). `examples/Example_Lab_Test_Graphs.ipynb` does the same in a notebook.

The link map, for standards specialists: every link between the source tables as stated in `schema/links.yaml` (key columns, rule) with its Link_Check rows, [https://kerfors.github.io/cdisc-for-all/examples/pages/link_map.html](https://kerfors.github.io/cdisc-for-all/examples/pages/link_map.html), written by `python examples/link_map.py --out examples/pages/link_map.html`. Link_Check as one page, every result with its reason as the report gives it, [https://kerfors.github.io/cdisc-for-all/examples/pages/link_check.html](https://kerfors.github.io/cdisc-for-all/examples/pages/link_check.html), written from `linked/link-check.ttl` by `python examples/link_check_page.py --out examples/pages/link_check.html`. Link_Check from one release to the next: the results only in the older report, only in the newer, and those that changed, with the pinned versions at both, [https://kerfors.github.io/cdisc-for-all/examples/pages/link_check_diff.html](https://kerfors.github.io/cdisc-for-all/examples/pages/link_check_diff.html), written for the last release before COSMoS Package 20 and the first with it (`ct-2026-09-25_cosmos-r19.4` and `ct-2026-09-25_cosmos-r20`) by `python examples/link_check_diff.py OLD_TAG NEW_TAG --out examples/pages/link_check_diff.html` (any two git refs; needs a clone with the tags). The review queries as one page, each with its comment, its text and its result, [https://kerfors.github.io/cdisc-for-all/examples/pages/review_queries.html](https://kerfors.github.io/cdisc-for-all/examples/pages/review_queries.html), written by `python examples/review_queries_page.py --out examples/pages/review_queries.html`.

Review queries, for standards specialists: SPARQL SELECTs that ask a question of the published content, over the same graphs as the test concept graph. Their answers are not published content: a row is a place to look, not a finding of this repository. [`examples/review_assigned_value_without_term.rq`](examples/review_assigned_value_without_term.rq): Dataset Specialization rows that assign a value and name a codelist but give no assigned term, whether the codelist has the value, and whether SDTM CT marks the codelist extensible; it names the links it follows. [`review_result_scales_valid_values.rq`](examples/review_result_scales_valid_values.rq), [`review_dec_data_type_valid_values.rq`](examples/review_dec_data_type_valid_values.rq) and [`review_dss_valid_values.rq`](examples/review_dss_valid_values.rq): BC result_scales, DEC data_type and Dataset Specialization cells whose value is not one of the valid values of CDISC's COSMoS curation guidelines ("BC Curation Principles and Completion GLs.xlsx", pinned in Reference_Versions.json as a rule document); [`review_required_cells.rq`](examples/review_required_cells.rq): BC and Dataset Specialization rows with no value in a column the same guidelines mark Required. [`review_findings_topic_assigned_value.rq`](examples/review_findings_topic_assigned_value.rq) and [`review_lowest_level_bc_without_dec.rq`](examples/review_lowest_level_bc_without_dec.rq): a --TESTCD Topic row without an assigned value, and a BC at the lowest level of the hierarchy without a Data Element Concept, from the guidelines' Curation Principles. Each comment quotes the guideline cells it tests. Their results for the current pins are in `examples/cookbook/results/`. A review query tests only what a published rule states; questions that rest on an expectation of ours are not kept here.

SPARQL cookbook, for anyone who writes queries: [`examples/cookbook/`](examples/cookbook/README.md). Short SPARQL SELECTs, one question each, from a test to its BC, the BC's hierarchy and Data Element Concepts, its Dataset Specializations, their variables, permitted values and relationships, and to codelists and NCIt; and from a test to its Dataset Specializations with the values they set, by its BC or by its test code; one text search; from an instrument to its test codes and their BCs; and the LOINC codes of BCs and Dataset Specializations. Each names the links it follows and has its result for the current pins in `results/`. The README opens with the prefix block and the patterns for the percent-encoded IRIs. `python examples/cookbook/run.py` runs every recipe and review query over the published graphs and stops if a result differs.

For AI agents and other machines: [`llms.txt`](llms.txt) (what is here, the rules to keep, every file and link) and [`catalog.ttl`](catalog.ttl) (DCAT + VoID: every graph and file with licence, version, triple count and SHA-256, and one linkset per link), both written by `linked/Make_Catalog.ipynb`. What each class and property means: [`schema/vocabulary.ttl`](schema/vocabulary.ttl), plain RDFS restated from the LinkML schema: every table as a class, every column as a property labelled with its published column name, every link with its tables, description and rule. Where a publisher describes a table or column (COSMoS BC and Dataset Specialization tables, SDTM CT, NCIt FLAT, the NCIt code–CUI map, NSV Registry), its text is there verbatim as `rdfs:comment`, with the document as `dcterms:source` and, for COSMoS, the slot of COSMoS's own model as `rdfs:seeAlso`; the texts are checked against the pinned documents. Written by `checks/00_Schema.ipynb`; Make_Catalog checks that every class and predicate of the graphs is declared in it.

For developers: [`examples/Getting_Started.ipynb`](examples/Getting_Started.ipynb) needs no clone and no build. It reads `catalog.ttl` from the Pages site, downloads the graphs it lists (checked against their SHA-256), loads them into Oxigraph, one named graph each, and follows Glucose one hop at a time, from the SDTM CT term to its NCIt concept, the COSMoS BC and its DECs, the Dataset Specializations and the CT terms they bind, naming the link each hop follows.

For AI assistants: [`mcp/cdisc_for_all_mcp.py`](mcp/cdisc_for_all_mcp.py) is a local MCP server (stdio). Like the getting-started notebook it reads `catalog.ttl` from the Pages site, downloads the published graphs once to `~/cdisc-for-all-data/` (SHA-256 checked) and loads them into Oxigraph; only published content, no sign-in source. Tools: `find_test` (text to SDTM CT term C-codes), `search` (one text over SDTM CT submission values, CDISC synonyms and NCI preferred terms, COSMoS BC names and synonyms, Dataset Specialization names and NCIt synonyms, each hit with its table, column and code; no row means not found in the pinned release; cookbook recipe 15), `test_concept` (the test concept graph of a C-code; `compact=True` leaves out the NCIt ancestors, the code–CUI map rows and the NCIt definitions, and returns Turtle with the cookbook prefixes), `dss_summary` (the Dataset Specializations of a C-code, one row per Specialization and variable that carries a value: by default those whose --TESTCD row assigns the test, as cookbook recipe 14; with `by="bc"` also those of the test's BC, as recipe 13), `describe` (every triple of one IRI, in and out), `sparql` (read-only). Resources: `llms.txt`, `catalog.ttl`, `schema/vocabulary.ttl`, `schema/links.yaml`. In Claude Desktop, with [uv](https://docs.astral.sh/uv/) installed, add it under `mcpServers` in the configuration file (on a Mac `~/Library/Application Support/Claude/claude_desktop_config.json`) and restart Claude Desktop. Claude Desktop does not see the Terminal's PATH, so give uv's full path, as `which uv` shows it (with Homebrew on a Mac: `/opt/homebrew/bin/uv`):

    {"mcpServers": {"cdisc-for-all": {"command": "/opt/homebrew/bin/uv", "args": ["run", "https://kerfors.github.io/cdisc-for-all/mcp/cdisc_for_all_mcp.py"]}}}

Without uv, in a venv with `pip install mcp==2.3.0 pyoxigraph==0.5.13`, the command is the venv's `python` and the argument the path of the downloaded script. The first tool call downloads and loads the graphs (about 160 MB, once).

The MCP server runs on the user's own computer. Where an assistant cannot start a local server (a web chat, a cloud workspace), the same answers come from a clone: the cookbook recipes in any SPARQL store or with `python examples/cookbook/run.py`, and the search of recipe 15 with `python examples/search_text.py "text"`.

## Layout

```
schema/          the LinkML schema (one module per source, links, the COSMoS model mapping), the generated SHACL and CSVW, and the vocabulary graph (vocabulary.ttl)
cfa/             the shared helper: reading, writing, IRIs, hashes, Schema sheets, Provenance
base/<source>/   reader notebook, downloads/ (not in git), the graph (.ttl), its Excel view (the lossless check), Provenance
linked/          Make_Links, Make_COSMoS_Model and Make_Catalog notebooks, the link graphs, the SSSOM mapping set of the general-name links, the COSMoS model graph, Link_Check (the report graph link-check.ttl and its view Link_Check.xlsx) (-signin files local, not in git)
llms.txt, catalog.ttl   the entry point for AI agents and the DCAT + VoID catalogue (written by Make_Catalog)
checks/          the schema check, the CSVW cross-check (rdf-tabular), the release check, the CI check (run by .github/workflows/ci.yml) and the builder of the release download
mcp/             the MCP server for AI assistants (one script)
examples/        a SPARQL CONSTRUCT query over the graphs (the test concept graph), test_concept.py to run it per test C-code, review queries (SPARQL SELECT), the SPARQL cookbook (cookbook/), an example notebook, a getting-started notebook for developers (published graphs, no clone), example pages for ten lab tests, Weight, and seven tests from the IS, EG, RE, MB and GF domains (pages/)
```

## Planned

In no fixed order. The last two are built as links by rule; what is still open is that CDISC publishes the codes and the key. They are described in detail in [PLANNED.md](PLANNED.md).

- **Dereferenceable IRIs**: today `def/`, `id/`, `link/` and `rule/` are identifiers only. Options: w3id redirects to generated pages, or the vocabulary graph served at `def/`.
- **SSSOM** for the other links by rule.
- **A DOI per release** (Zenodo), citable.
- **Named relations, in a separate repository.** cdisc-for-all states what the sources publish: that two rows are linked, by a published key or a stated rule, without saying what the link means. A separate repository will add that meaning as named relations, for example that a Dataset Specialization specializes a BC, or that one concept is broader than another. It starts from competency questions, the questions a study designer asks of the content, answering those with the fewest dependencies first. Every statement there is marked as interpretation and points back to the cdisc-for-all link it rests on, so a reader can always tell what CDISC and NCI published from what that layer adds. It reuses existing vocabularies (SKOS, the OBO Relation Ontology) where their meaning fits.
- **Codes for COSMoS Result Scale and Result Data Type**: COSMoS publishes both as words only; asked of CDISC as BCD-98. Since Package 20 no BC uses the result scale Temporal. Result Scale has a link by rule to the terms of SDTM CT C177910, until COSMoS publishes the codes; Result Data Type stays text. Details in [PLANNED.md](PLANNED.md#1-cosmos-result-scale-and-result-data-type-words-not-codes).
- **Instrument membership**: which instrument (QSCAT, FTCAT, CCCAT) an item belongs to, by the test-code codelist named after the instrument. Done as a link by rule from the instrument term to its test-code codelist (`schema/links.yaml`); the items and their BCs follow by published codes (cookbook recipe 16). A published key is still raised with CDISC as BCD-91. Details in [PLANNED.md](PLANNED.md#2-instrument-membership).

Further out, not planned: [IDEAS.md](IDEAS.md) (a QUDT unit layer).

Questions and comments: [GitHub issues](https://github.com/kerfors/cdisc-for-all/issues).

## Content and licences

The code, the schema and the documentation written for this repository are under the MIT licence ([LICENSE](LICENSE)). The content generated from the sources stays under the terms of its publishers:

- NCI Thesaurus: Creative Commons Attribution 4.0 International (CC BY 4.0), [NCI Thesaurus Terms of Use](https://evs.nci.nih.gov/ftp1/NCI_Thesaurus/ThesaurusTermsofUse.htm). The NCIt content here is derived from the NCI Thesaurus, produced by NCI Enterprise Vocabulary Services; "NCI Thesaurus" is a trademark of the National Cancer Institute.
- COSMoS: MIT licence, Copyright CDISC ([cdisc-org/COSMoS](https://github.com/cdisc-org/COSMoS)).
- SDTM Controlled Terminology and the Non-Standard Variable Registry: the terms of CDISC and NCI EVS.
- SDTMIG and SDTM Model variable tables, and SDTMIG Appendix D: downloaded with a cdisc.org sign-in. The files, their graphs and views, the links to and from their rows and the Link_Check results of those links (the `-signin` files of `linked/`) are not in this repository; each user downloads the files and builds these locally.
