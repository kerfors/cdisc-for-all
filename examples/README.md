# Examples

Ways to use the graphs. All of them read published content only.

| What | Where |
|---|---|
| Test concept pages, link map, Link_Check pages, review queries page | [`pages/`](pages/README.md), with the command that writes each |
| SPARQL cookbook: short queries, one question each | [`cookbook/`](cookbook/README.md) |
| Getting started: the published graphs in Oxigraph, no clone, Glucose one hop at a time | [`Getting_Started.ipynb`](Getting_Started.ipynb), needs only pyoxigraph and pandas |
| The test concept graph in a notebook | [`Example_Lab_Test_Graphs.ipynb`](Example_Lab_Test_Graphs.ipynb) |
| One text search over CT terms, BCs, Dataset Specializations and NCIt synonyms | `python examples/search_text.py "text"` |

## The test concept graph

From the C-code of an SDTM CT test term, `test_concept.py` writes a graph and a page to read it: the test, its NCIt concept, the COSMoS BC with its Data Element Concepts, the CT terms bound to them, and the Dataset Specializations. Every triple is a triple of the graphs.

    python3 -m venv ~/venvs/cdisc-for-all
    ~/venvs/cdisc-for-all/bin/pip install -r requirements.txt
    ~/venvs/cdisc-for-all/bin/python examples/test_concept.py C105585 C64853

The BC is found in two ways: by the NCIt concept it shares with the test, and by the Dataset Specializations whose --TESTCD row assigns the test. The second is why WEIGHT reaches Body Weight, where COSMoS puts the Specialization WEIGHT, and not only Weight. The query, with the full description, is [`test_concept_graph.rq`](test_concept_graph.rq).

## Review queries

Each query tests the published content against a published rule, and only that. A row in its result is a place to look, not a finding of this repository. Questions that rest on an expectation of ours are not kept here.

| Query | Returns |
|---|---|
| [`review_assigned_value_without_term.rq`](review_assigned_value_without_term.rq) | Dataset Specialization rows that assign a value and name a codelist but give no assigned term; whether the codelist has the value, and whether it is extensible |
| [`review_result_scales_valid_values.rq`](review_result_scales_valid_values.rq) | BC `result_scales` outside the valid values |
| [`review_dec_data_type_valid_values.rq`](review_dec_data_type_valid_values.rq) | DEC `data_type` outside the valid values |
| [`review_dss_valid_values.rq`](review_dss_valid_values.rq) | Dataset Specialization cells outside the valid values |
| [`review_required_cells.rq`](review_required_cells.rq) | BC and Dataset Specialization rows with no value in a Required column |
| [`review_findings_topic_assigned_value.rq`](review_findings_topic_assigned_value.rq) | --TESTCD Topic rows without an assigned value |
| [`review_lowest_level_bc_without_dec.rq`](review_lowest_level_bc_without_dec.rq) | BCs at the lowest level of the hierarchy without a Data Element Concept |

The rules are those of CDISC's COSMoS curation guidelines ("BC Curation Principles and Completion GLs.xlsx", pinned in `Reference_Versions.json` as a rule document). The comment in each query quotes the cells it tests. Results for the current pins are in [`cookbook/results/`](cookbook/results/) and on the [review queries page](https://kerfors.github.io/cdisc-for-all/examples/pages/review_queries.html).
