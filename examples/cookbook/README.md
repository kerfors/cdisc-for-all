# SPARQL cookbook

Short SPARQL SELECT queries over the published graphs, one plain question each, for the upstream view: what is defined about a test, and why, before any data is captured. Each recipe is one `.rq` file that runs on its own, names the links it follows, and has its result for the current pins in [`results/`](results/), as run. A result is the answer to a query over the published content, not published content itself.

The graphs: the base graphs (`base/<source>/<source>.ttl`), the link graphs (`linked/links.ttl`, `linked/by-rule.ttl`), the COSMoS model graph (`linked/cosmos-model.ttl`) and the vocabulary (`schema/vocabulary.ttl`), queried as one union. These are the Turtle files that [`catalog.ttl`](../../catalog.ttl) lists. No sign-in content (SDTMIG, SDTM Model, SDTMIG Appendix D) is used.

## Recipes

A recipe with a parameter has it in its `VALUES` line, with the example given here.

| | Question | Example | Links followed |
|---|---|---|---|
| [01](01_find_test.rq) | Find a test by code or name | "glucose" | none |
| [02](02_bc_for_test.rq) | Is there a Biomedical Concept for this test? | C105585 | sdtm-ct to NCIt; cosmos biomedical concept to NCIt |
| [03](03_bc_hierarchy.rq) | Where does the BC sit in the hierarchy? | C63321 | cosmos hierarchy to parent |
| [04](04_bc_data_element_concepts.rq) | What does the BC define (its Data Element Concepts)? | C105585 | (COSMoS BC model) |
| [05](05_dataset_specializations_of_bc.rq) | How is the BC specialised for SDTM (its Dataset Specializations)? | C105585 | (COSMoS SDTM model) |
| [06](06_specialization_variables.rq) | What does a Dataset Specialization specify? | GLUCSERPL | none |
| [07](07_permitted_values.rq) | What values are permitted for a variable? | GLUCSERPL, LBORRESU | cosmos value list to term (by rule) |
| [08](08_specialization_relationships.rq) | Which relationships does a Dataset Specialization state? | GLUCSERPL | cosmos relationship object (by rule) |
| [09](09_non_standard_variables.rq) | Which non-standard variables do the Dataset Specializations use? | none | cosmos dataset specialization to nsv (by rule) |
| [10](10_codelist_terms.rq) | What are the terms of a codelist? | C78734 | sdtm-ct term to codelist |
| [11](11_codelists_of_concept.rq) | Which codelists hold this concept? | C25613 | none |
| [12](12_ncit_concept.rq) | What does NCIt say about a concept? | C105585 | ncit concept to parent; code-CUI map to NCIt |
| [13](13_dataset_specializations_of_test.rq) | Which Dataset Specializations are there for a test, and what values do they set? | C105585 | sdtm-ct to NCIt; cosmos biomedical concept to NCIt; cosmos dataset specialization to data element concept, to assigned term, to biomedical concept |
| [14](14_dataset_specializations_assigning_test.rq) | Which Dataset Specializations assign a test, and what values do they set? | C163446 | cosmos dataset specialization to assigned term |
| [15](15_search_text.rq) | Is there a CT term, a BC or a Dataset Specialization for this text? | "Borg" | none |
| [16](16_instrument_items.rq) | What are the test codes of an instrument, and which of them have a BC? | C121005 | sdtm-ct instrument term to test codes (by rule); sdtm-ct term to codelist; sdtm-ct to NCIt; cosmos hierarchy to NCIt |
| [17](17_loinc_codes.rq) | Which LOINC codes does COSMoS give, on the BC and on its Dataset Specializations? | none | cosmos biomedical concept to hierarchy; cosmos dataset specialization to biomedical concept |

**Recipe 15 and absence.** Recipe 15 searches seven published columns in one call: SDTM CT CDISC Submission Value, CDISC Synonym(s) and NCI Preferred Term, the COSMoS BC hierarchy bc_short_name and bc_synonyms, the COSMoS Dataset Specialization short_name, and NCIt FLAT synonyms (one cell per concept, the names separated by "|"). Each result row is one matched cell with its table, column and the code of its row; for an NCIt synonyms cell also `matched_name`, each name of the cell that contains the text (the cell split at the separator "|" that the NCI EVS ReadMe gives). An empty result means that no cell of these columns contains the text in the pinned release; it does not cover other columns, or NCIt concepts outside the scope (README, Sources). The match is a substring of the text as given, so search a word or an abbreviation alone as well before reading an empty result as absence. From a clone, without the MCP server: `python examples/search_text.py "Borg CR10"`. In the MCP server: the tool `search`.

The review queries, for standards specialists, are in `examples/` and run with the recipes: [`review_assigned_value_without_term.rq`](../review_assigned_value_without_term.rq) (a value assigned with a codelist but no assigned term, and whether the codelist is extensible); [`review_result_scales_valid_values.rq`](../review_result_scales_valid_values.rq), [`review_dec_data_type_valid_values.rq`](../review_dec_data_type_valid_values.rq) and [`review_dss_valid_values.rq`](../review_dss_valid_values.rq) (cells against the valid values of the COSMoS curation guidelines, a pinned rule document); [`review_required_cells.rq`](../review_required_cells.rq) (columns the same guidelines mark Required); [`review_findings_topic_assigned_value.rq`](../review_findings_topic_assigned_value.rq) and [`review_lowest_level_bc_without_dec.rq`](../review_lowest_level_bc_without_dec.rq) (two Curation Principles: the findings Topic has an assigned value, a lowest-level BC has DECs). Their results are in `results/` too, and on one page with their comments and texts: [review queries page](https://kerfors.github.io/cdisc-for-all/examples/pages/review_queries.html). A review query asks a question of the published content; its answer is not published content: a row is a place to look, not a finding of this repository. It runs over the union of the published base graphs, the link graphs (`linked/links.ttl`, `linked/by-rule.ttl`) and the COSMoS model graph (`linked/cosmos-model.ttl`); no sign-in content is used. A query's comment states the question and its definitions only; its result for the current pins is its CSV. A review query tests only what a published rule states.

The links are described in [`schema/links.yaml`](../../schema/links.yaml) and drawn in the [link map](https://kerfors.github.io/cdisc-for-all/examples/pages/link_map.html).

## Patterns

**Prefixes.** Every recipe opens with the same block (recipe 16 adds one prefix):

```sparql
PREFIX ct:    <https://kerfors.github.io/cdisc-for-all/def/sdtm-ct/SDTM%20Terminology#>
PREFIX ctl:   <https://kerfors.github.io/cdisc-for-all/link/sdtm-ct/SDTM%20Terminology#>
PREFIX nci:   <https://kerfors.github.io/cdisc-for-all/def/ncit-flat/Thesaurus#>
PREFIX ncil:  <https://kerfors.github.io/cdisc-for-all/link/ncit-flat/Thesaurus#>
PREFIX bc:    <https://kerfors.github.io/cdisc-for-all/def/cosmos/cdisc_biomedical_concepts_latest#>
PREFIX bcl:   <https://kerfors.github.io/cdisc-for-all/link/cosmos/cdisc_biomedical_concepts_latest#>
PREFIX bch:   <https://kerfors.github.io/cdisc-for-all/def/cosmos/cdisc_biomedical_concepts_hierarchy_latest#>
PREFIX bchl:  <https://kerfors.github.io/cdisc-for-all/link/cosmos/cdisc_biomedical_concepts_hierarchy_latest#>
PREFIX ds:    <https://kerfors.github.io/cdisc-for-all/def/cosmos/cdisc_sdtm_dataset_specializations_latest#>
PREFIX dsl:   <https://kerfors.github.io/cdisc-for-all/link/cosmos/cdisc_sdtm_dataset_specializations_latest#>
PREFIX dsr:   <https://kerfors.github.io/cdisc-for-all/rule/cosmos/cdisc_sdtm_dataset_specializations_latest#>
PREFIX cui:   <https://kerfors.github.io/cdisc-for-all/def/nci-code-cui-map/nci_code_cui_map#>
PREFIX cuil:  <https://kerfors.github.io/cdisc-for-all/link/nci-code-cui-map/nci_code_cui_map#>
PREFIX nsv:   <https://kerfors.github.io/cdisc-for-all/def/nsv-registry/Approved%20NSVs-alpha#>
PREFIX cbc:   <https://www.cdisc.org/cosmos/biomedical_concept_v1.0>
PREFIX csdtm: <https://www.cdisc.org/cosmos/sdtm_v1.0/>
```

`def/` holds the published columns, `link/` the links on published keys, `rule/` the links by rule. `cbc:` and `csdtm:` are COSMoS's own model IRIs (the BC prefix runs into the local name, as COSMoS publishes it).

**Percent-encoded column names.** A column name with spaces or brackets is percent-encoded in its IRI, and SPARQL allows `%hh` in a prefixed name: `ct:CDISC%20Submission%20Value`, `ct:Codelist%20Extensible%20%28Yes%2FNo%29`.

**A "/" in the local name.** The by-rule links name the target table after a "/": escape it with a backslash, `dsr:value_list\/sdtm-ct\/SDTM%20Terminology` (recipe 07), or write the full IRI in `<...>`.

**Row IRIs.** A row's IRI is made by rule from the table and its key ([DESIGN.md](../../DESIGN.md#identifiers)). To start from a row, build its IRI with `BIND(IRI(CONCAT(...)))` (recipe 10: a codelist row, whose empty Codelist Code gives an empty segment, `...SDTM%20Terminology//C78734`), or find it by a column value (most recipes).

**Parameters.** One `VALUES` line per recipe that has a parameter; a pair of parameters is `VALUES (?a ?b) { ("x" "y") }` (recipe 07).

**Values as published.** A multi-value cell is one literal (`value_list` "mg/dL;g/L;mmol/L"); the COSMoS model graph has one triple per part (`csdtm:valueList`). Empty cells have no triple, so optional columns are in `OPTIONAL`.

## Running the recipes

- In the MCP server ([`mcp/`](../../mcp/)): paste a recipe into the `sparql` tool.
- In any SPARQL store: load the Turtle files above into one store and query their union.
- All at once, from a clone, with pyoxigraph (`requirements.txt`): `python examples/cookbook/run.py` runs every recipe and review query over the files `catalog.ttl` lists (each SHA-256 checked) and stops at the first result that differs from its CSV in `results/`. After a rebuild that changes a published graph, `python examples/cookbook/run.py --write` writes the new results.
