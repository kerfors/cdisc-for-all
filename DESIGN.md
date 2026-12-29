# Design

How cdisc-for-all is built and checked, and why. For what it is and where to start, see the [README](README.md).

## The two layers

**base** has one reader per source. A reader writes the source as an RDF graph in its published shape, with every non-empty cell as a literal. The only selection is the [scope](#scope). Beside each graph is an Excel view generated from it, which is used to show that the graph is lossless.

**linked** reads only the base graphs and pinned rule documents (COSMoS's own LinkML model). It holds:

- the links on published keys (`links.ttl`) and the links by rule (`by-rule.ttl`). Each link is stated in [`schema/links.yaml`](schema/links.yaml) with its key columns and rule
- an SSSOM mapping set (`by-rule.sssom.tsv`) of the links whose rule matches a general name, with the part of the rule that matched on each row
- the COSMoS export in COSMoS's authored model (`cosmos-model.ttl`)
- Link_Check: the SHACL validation report as a graph (`link-check.ttl`), with `Link_Check.xlsx` as its view, for reading and for the conversation with CDISC.

Nothing is derived. A view may show the same published facts in another shape (for example the inverse of a published link) when it is lossless, adds no value of ours, and states its rule.

There are no files made for one consumer, such as an Excel file per observation class. A consumer queries the graphs.

## What Link_Check reports

- Every published key that does not resolve.
- Every name that a stated rule does not find, unless the rule states why such a name is not reported.
- Every link to a row that carries a marker its source publishes. COSMoS marks a retired BC with "[RETIRED]" at the end of its bc_short_name, and each Dataset Specialization row linked to such a BC is listed. The row and the link stay.

There is one `sh:ValidationResult` per row, with an IRI (`check/<link shape>/<row>`), the link column as `sh:resultPath` and the reason as a second `sh:resultMessage`.

## Why the links have no names

CDISC and NCI EVS publish keys between their tables, but not what a link means. COSMoS describes the bc_id of a Dataset Specialization as "Biomedical Concept identifier foreign key", not as "specializes" or "is a kind of". So the link is called "cosmos dataset specialization to biomedical concept". A name with a meaning would be our interpretation, passed on as if the source had said it.

- **Where a publisher describes a link column**, its text is in `schema/vocabulary.ttl`, verbatim (`rdfs:comment`), with its source (`dcterms:source`) and, for COSMoS, the slot of COSMoS's own model (`rdfs:seeAlso`).
- **Where COSMoS names the relationship**, the link carries that name. Each relationship row of a Dataset Specialization has a `predicate_term`, so the link from the row to its object has a second link with that term as its property, such as IS_SPECIMEN_TESTED_IN from LBSPEC to LBTESTCD. The `predicate_term` and `linking_phrase` cells are also in the base graph as published.
- **The SSSOM mapping set** uses one predicate of this project, `cfa_links:matchedByStatedRule`. It uses no SKOS mapping predicate: skos:exactMatch or skos:broadMatch would claim a sameness or a broader meaning that the sources do not state.

Named relations are interpretation. They are [planned](PLANNED.md) in a separate repository.

## What stays as text

Every published value is in the base graphs, also when nothing links from it. The main cells that refer to something and have no link:

- **No table here to link to.** LOINC codes (COSMoS `code`, and the values of LBLOINC and MBLOINC; cookbook recipe 17 shows them side by side), and names of external dictionaries and standards, such as MedDRA and ISO 8601. COSMoS `subset_codelist` names a subset that the export has no table for; its values are in `value_list`, which is linked.
- **No codelist published.** COSMoS `data_type` of a Data Element Concept (see [PLANNED.md](PLANNED.md)).
- **The same fact is already linked by code.** Instrument names in COSMoS `bc_categories`: an instrument is reached by its codes (cookbook recipe 16). `concept in subset` of NCIt names the codelists of a term; SDTM CT gives them as codes. It also names subsets outside the scope.
- **About submission, not used here.** COSMoS `origin_type` and `origin_source`.

## Scope

- **SDTM CT**: every codelist row and every term row of the file.
- **NCIt**: the concepts of the SDTM CT codelists and terms, the COSMoS concepts and the SDTM Model variable concepts, with all their ancestors.
- **COSMoS**: the `_latest` files of `export/` in [cdisc-org/COSMoS](https://github.com/cdisc-org/COSMoS), not the archived packages.
- **The NCIt code to CUI map** has no release. It is pinned by date and SHA-256.
- **SDTMIG versions.** A COSMoS Dataset Specialization row is linked to SDTMIG v3.4 and SDTM v2.0 only where the SDTMIG versions it is published for (`sdtmig_start_version`, `sdtmig_end_version`) include 3-4. A row published only for another version stays unlinked there, and is not reported.

**What depends on the sign-in sources.** Without a cdisc.org sign-in, three published files cannot be rebuilt exactly. They are published as built, with their inputs and hashes in Provenance.

| File | Why |
|---|---|
| `ncit-flat.ttl` | its scope includes the SDTM Model variable concepts |
| `by-rule.ttl` | a COSMoS row with nsv_flag Y is linked to the NSV Registry only where it has no SDTMIG or SDTM Model link |
| `link-check.ttl` and `Link_Check.xlsx` | they list the results of those NSV links |

## Pins and releases

Every source version, file and SHA-256 is in [`Reference_Versions.json`](Reference_Versions.json). A reader stops if a source file differs from its pin. A pin is moved by a decision and a rebuild.

A release is one git tag per pin set, named `ct-<SDTM CT date>_cosmos-r<COSMoS package>`, with `.2`, `.3` when another pin moves or is added while these two stay. The whole pin set is in `dcat:version` of the catalogue.

Each tag from `ct-2026-09-25_cosmos-r19.2` on has a [GitHub release](https://github.com/kerfors/cdisc-for-all/releases) with one download, `cdisc-for-all_<tag>.tar.gz`: every RDF file and the SSSOM file that `catalog.ttl` lists, `catalog.ttl` with the SHA-256 of each, and `LICENSE`. It has no Excel views and no sign-in content. CI builds it from the tagged commit with `checks/make_download.py`, reproducibly, and attaches its SHA-256 (`SHA256SUMS`).

## Identifiers

IRIs are in the namespace `https://kerfors.github.io/cdisc-for-all/` and are made by rule from the published table, column and key (percent-encoded). They are for this repository's own use and are stable only within a pin. They are not dereferenceable: the namespace is also the GitHub Pages address, but no IRI under def/, id/, link/, rule/ or check/ is a file there. NCIt concepts keep NCI's own IRIs.

## How it is checked

- **One schema.** A LinkML schema describes the base graphs and the links. The SHACL shapes, the CSVW metadata and the vocabulary are generated from it. Structural shapes must pass; link shapes give Link_Check.
- **Lossless.** A base graph is lossless when its Excel view, sorted by key and read back as text, has the same SHA-256 as the source table read as text.
- **Same graph from another tool.** Each base graph is compared with the one that rdf-tabular, the reference CSVW implementation, makes from the published files.
- **Content hash.** Each graph has the SHA-256 of its canonical N-Triples (RDFC-1.0; the graphs have no blank nodes).
- **Vocabulary.** Make_Catalog checks that every class and predicate of the graphs is declared in `schema/vocabulary.ttl`. The publisher descriptions in it are checked against the pinned documents.
- **New releases.** `checks/release_check.py` compares each pin, and each pinned publisher document, with what its publisher publishes now. It only reports. The cdisc.org sign-in sources are checked by hand.
- **CI**, on every push and pull request, checks the published files only: `checks/ci_check.py` (checksums, structural shapes, and Link_Check except the NSV links that depend on the sign-in sources) and `examples/cookbook/run.py`.

The comment at the top of each script in `checks/` says exactly what it compares.

## Layout

```
schema/          the LinkML schema: one module per source, the links, the COSMoS model mapping;
                 generated from it: SHACL, CSVW, vocabulary.ttl
cfa/             the shared Python helper
base/<source>/   reader notebook, downloads/ (not in git), graph, Excel view, Provenance
linked/          Make_Links, Make_COSMoS_Model and Make_Catalog notebooks and what they write
                 (-signin files are local, not in git)
llms.txt, catalog.ttl   written by Make_Catalog
checks/          schema check, CSVW cross-check, release check, CI check, release download
mcp/             the MCP server
examples/        test concept graph, pages, review queries, cookbook, notebooks
```
