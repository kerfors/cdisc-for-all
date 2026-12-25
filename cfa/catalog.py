"""The catalogue (DCAT + VoID, catalog.ttl) and the guide for AI agents (llms.txt), both from
what the repository already states: Reference_Versions.json (the pins), the Provenance files
of the base and linked layers, and schema/links.yaml. Nothing is counted or classified here:
the triple counts and hashes are those the Provenance files record."""
import json
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, RDF, RDFS, XSD

from cfa.pins import file_sha256

SITE = 'https://kerfors.github.io/cdisc-for-all/'
REPO = 'https://github.com/kerfors/cdisc-for-all'
CAT = Namespace(SITE + 'catalog#')
VOID = Namespace('http://rdfs.org/ns/void#')
SPDX = Namespace('http://spdx.org/rdf/terms#')
MIT = URIRef('https://opensource.org/licenses/MIT')
# the licence of each source's content, as the README states it; a URI where the publisher gives one
LICENCE = {'ncit-flat': URIRef('https://creativecommons.org/licenses/by/4.0/'),
           'nci-code-cui-map': URIRef('https://creativecommons.org/licenses/by/4.0/'),
           'cosmos': MIT}
RIGHTS = {'sdtm-ct': 'The terms of CDISC and NCI EVS.', 'nsv-registry': 'The terms of CDISC and NCI EVS.',
          'ncit-flat': 'NCI Thesaurus Terms of Use: https://evs.nci.nih.gov/ftp1/NCI_Thesaurus/ThesaurusTermsofUse.htm',
          'nci-code-cui-map': 'NCI Thesaurus Terms of Use: https://evs.nci.nih.gov/ftp1/NCI_Thesaurus/ThesaurusTermsofUse.htm',
          'cosmos': 'MIT licence, Copyright CDISC.',
          'sdtmig': 'cdisc.org sign-in: the graph, its view and its links are built locally and not published.',
          'sdtmig-fragments': 'cdisc.org sign-in: the graph and its view are built locally and not published.',
          'sdtm-model': 'cdisc.org sign-in: the graph, its view and its links are built locally and not published.'}
MEDIA = {'.ttl': 'text/turtle', '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
         '.tsv': 'text/tab-separated-values', '.json': 'application/json', '.html': 'text/html'}
NOT_A_PRODUCT = ('Not a CDISC or NCI product, and not a normative CDISC artifact: an independent project that reads what '
                 'CDISC and NCI EVS publish. The content stays under the terms of its publishers.')
PREFIXES = {'dcat': DCAT, 'dcterms': DCTERMS, 'void': VOID, 'spdx': SPDX, 'cat': CAT, 'rdfs': RDFS}


def _distribution(g, dataset, root, rel, title):
    """A distribution of dataset: the published file rel (relative to the repository root)."""
    path = root / rel
    d = CAT['file/' + rel]
    g.add((dataset, DCAT.distribution, d))
    g.add((d, RDF.type, DCAT.Distribution))
    g.add((d, DCTERMS.title, Literal(title)))
    g.add((d, DCAT.downloadURL, URIRef(SITE + rel.replace(' ', '%20'))))
    g.add((d, DCAT.mediaType, URIRef('https://www.iana.org/assignments/media-types/' + MEDIA[path.suffix])))
    c = BNode()
    g.add((d, SPDX.checksum, c))
    g.add((c, SPDX.algorithm, SPDX.checksumAlgorithm_sha256))
    g.add((c, SPDX.checksumValue, Literal(file_sha256(path), datatype=XSD.hexBinary)))
    return d


def pin_set(pins):
    """The pin set as one text: source and version of every pin, in the order of Reference_Versions.json."""
    return '; '.join(f"{src} {pin['version']}" for src, pin in pins.items())


def catalog(root, specs):
    """The catalogue graph. root: the repository root; specs: cfa.link.load_links(...)."""
    root = Path(root)
    pins = json.loads((root / 'Reference_Versions.json').read_text(encoding='utf-8'))
    linked = json.loads((root / 'linked' / 'Provenance.json').read_text(encoding='utf-8'))
    model = json.loads((root / 'linked' / 'Provenance_COSMoS_Model.json').read_text(encoding='utf-8'))
    g = Graph()
    cat = CAT['catalog']
    g.add((cat, RDF.type, DCAT.Catalog))
    g.add((cat, DCTERMS.title, Literal('cdisc-for-all')))
    g.add((cat, DCTERMS.description, Literal('CDISC and NCIt content as published, linked: the base graphs (one per source, '
                                             'as published), the link graphs, the COSMoS model graph, Link_Check (the SHACL validation report) and the SSSOM mapping set. '
                                             f'{NOT_A_PRODUCT}')))
    g.add((cat, DCTERMS.license, MIT))
    g.add((cat, DCAT.landingPage, URIRef(SITE)))
    # the version of the catalogue: the pin set, every pin of Reference_Versions.json as source and version;
    # the git tag of a release names the same pin set (README, "Sources")
    g.add((cat, URIRef(str(DCAT) + 'version'), Literal(pin_set(pins))))
    g.add((cat, RDFS.seeAlso, URIRef(REPO)))
    graphs = {}
    for src, pin in pins.items():
        ds = URIRef(SITE + 'graph/' + src)
        graphs[src] = ds
        g.add((cat, DCAT.dataset, ds))
        for t in (DCAT.Dataset, VOID.Dataset):
            g.add((ds, RDF.type, t))
        g.add((ds, DCTERMS.title, Literal(f"{pin['title']} (base graph)")))
        g.add((ds, DCTERMS.publisher, Literal(pin['publisher'])))
        g.add((ds, URIRef(str(DCAT) + 'version'), Literal(pin['version'])))
        if pin.get('url') or pin.get('repository'):
            g.add((ds, DCTERMS.source, URIRef(pin.get('url') or pin['repository'])))
        g.add((ds, DCTERMS.rights, Literal(RIGHTS[src])))
        if src in LICENCE:
            g.add((ds, DCTERMS.license, LICENCE[src]))
        prov = root / 'base' / src / 'Provenance.json'
        ttl = root / 'base' / src / f'{src}.ttl'
        if not prov.exists() or not ttl.exists() or pin['access'] != 'public':
            g.add((ds, DCTERMS.accessRights, Literal('Not published: ' + RIGHTS[src])))
            continue
        p = json.loads(prov.read_text(encoding='utf-8'))
        if p['graph'] != str(ds):
            raise ValueError(f"{src}: Provenance graph {p['graph']} is not {ds}")
        g.add((ds, VOID.triples, Literal(p['triples'])))
        d = _distribution(g, ds, root, f'base/{src}/{src}.ttl', 'the base graph (Turtle)')
        g.add((ds, VOID.dataDump, URIRef(SITE + f'base/{src}/{src}.ttl')))
        for x in sorted((root / 'base' / src).glob('*.xlsx')):
            _distribution(g, ds, root, f'base/{src}/{x.name}', 'Excel view of the base graph, for reading and for the lossless check; the graph is the content')
    for part, info in sorted(linked['link_graphs'].items()):
        if part.endswith('-signin'):
            continue
        ds = URIRef(info['graph'])
        g.add((cat, DCAT.dataset, ds))
        for t in (DCAT.Dataset, VOID.Dataset):
            g.add((ds, RDF.type, t))
        g.add((ds, DCTERMS.title, Literal('Link graph: ' + ('published-key links' if part == 'links' else 'links by rule'))))
        g.add((ds, DCTERMS.license, MIT))
        g.add((ds, VOID.triples, Literal(info['triples'])))
        _distribution(g, ds, root, f"linked/{info['file']}", 'the link graph (Turtle)')
        g.add((ds, VOID.dataDump, URIRef(SITE + f"linked/{info['file']}")))
        g.add((ds, RDFS.comment, Literal('The links to and from the sign-in sources are in a -signin file, built locally and not published.')))
    ds = URIRef(model['graph'])
    g.add((cat, DCAT.dataset, ds))
    for t in (DCAT.Dataset, VOID.Dataset):
        g.add((ds, RDF.type, t))
    g.add((ds, DCTERMS.title, Literal("COSMoS model graph: the COSMoS export in COSMoS's authored model")))
    g.add((ds, DCTERMS.license, MIT))
    g.add((ds, VOID.triples, Literal(model['triples'])))
    _distribution(g, ds, root, f"linked/{model['file']}", 'the COSMoS model graph (Turtle)')
    g.add((ds, VOID.dataDump, URIRef(SITE + f"linked/{model['file']}")))
    voc = URIRef(SITE + 'graph/vocabulary')
    g.add((cat, DCAT.dataset, voc))
    for t in (DCAT.Dataset, VOID.Dataset):
        g.add((voc, RDF.type, t))
    g.add((voc, DCTERMS.title, Literal('Vocabulary: the classes and properties the graphs use, in RDFS, restated from the LinkML schema')))
    g.add((voc, DCTERMS.license, MIT))
    _distribution(g, voc, root, 'schema/vocabulary.ttl', 'the vocabulary (Turtle)')
    g.add((voc, VOID.dataDump, URIRef(SITE + 'schema/vocabulary.ttl')))
    info = linked['link_check_graphs']['link-check']
    rep = URIRef(info['graph'])
    g.add((cat, DCAT.dataset, rep))
    for t in (DCAT.Dataset, VOID.Dataset):
        g.add((rep, RDF.type, t))
    g.add((rep, DCTERMS.title, Literal('Link_Check: every reference in the published content that does not resolve, '
                                       'and every link to a row that carries a marker its source publishes, such as COSMoS "[RETIRED]"')))
    g.add((rep, DCTERMS.license, MIT))
    g.add((rep, VOID.triples, Literal(info['triples'])))
    _distribution(g, rep, root, f"linked/{info['file']}", 'the SHACL validation report of the link shapes (Turtle), one sh:ValidationResult per Link_Check row')
    g.add((rep, VOID.dataDump, URIRef(SITE + f"linked/{info['file']}")))
    _distribution(g, rep, root, 'linked/Link_Check.xlsx', 'Link_Check view (Excel), rendered from the report graph, for reading and for the conversation with CDISC')
    g.add((rep, RDFS.comment, Literal('The results of the links that start from or end at a row of a sign-in source are in link-check-signin.ttl and its view Link_Check-signin.xlsx, built locally and not published.')))
    mapping = CAT['sssom']
    g.add((cat, DCAT.dataset, mapping))
    g.add((mapping, RDF.type, DCAT.Dataset))
    g.add((mapping, DCTERMS.title, Literal('SSSOM mapping set of the links by a rule that matches a general name')))
    g.add((mapping, DCTERMS.license, MIT))
    for part, info in sorted(linked['sssom'].items()):
        if not part.endswith('-signin'):
            _distribution(g, mapping, root, f"linked/{info['file']}", 'SSSOM TSV')
    for s in specs:
        ls = CAT['linkset/' + s['name'].replace(' ', '_')]
        part = URIRef(SITE + 'graph/' + ('links' if s['kind'] == 'published key' else 'by-rule'))
        g.add((ls, RDF.type, VOID.Linkset))
        g.add((part, VOID.subset, ls))
        g.add((ls, DCTERMS.title, Literal(s['name'])))
        g.add((ls, DCTERMS.description, Literal(s['description'])))
        g.add((ls, VOID.linkPredicate, URIRef(s['iri'])))
        for iri in s['names'].values():
            g.add((ls, VOID.linkPredicate, URIRef(iri)))
        g.add((ls, VOID.subjectsTarget, graphs[s['domain_source']]))
        g.add((ls, VOID.objectsTarget, graphs[s['range_source']]))
        g.add((ls, DCTERMS.type, Literal(s['kind'])))
        if s['rule']:
            g.add((ls, RDFS.comment, Literal('Rule: ' + s['rule'])))
        if s['named_by_rule']:
            g.add((ls, RDFS.comment, Literal(s['named_by_rule'])))
        if {s['domain_source'], s['range_source']} & {'sdtmig', 'sdtm-model', 'sdtmig-fragments'}:
            g.add((ls, DCTERMS.accessRights, Literal('Built locally, not published: it starts from or ends at a sign-in source.')))
    return g


def llms_txt(root, specs, g):
    """The guide for AI agents, in the llms.txt layout (title, summary, sections of links)."""
    root = Path(root)
    pins = json.loads((root / 'Reference_Versions.json').read_text(encoding='utf-8'))
    out = ['# cdisc-for-all', '',
           '> CDISC and NCIt content as published, linked: one RDF graph per source in the shape the source publishes, '
           'the links between the sources as RDF, and a report (Link_Check, the SHACL validation report, as RDF) of every reference that does not resolve. '
           'For study design: what is defined about a lab test, and why.', '',
           NOT_A_PRODUCT, '',
           'Rules an agent should keep: every literal is a cell of the source as published (column names kept); a link rests on a '
           'published key or on a stated rule (links by rule are in their own graph); broken references are reported in Link_Check, '
           'not repaired; nothing is added: no classification, no counts, no interpretation. Do not present an inference as published content. '
           'A link is named by its two ends and its key or rule, not by a meaning: the sources publish keys, not what a link means, so do not read a link '
           'as sameness, hierarchy or part-of. One exception: between the variables of a Dataset Specialization COSMoS itself names the relation '
           '(predicate_term), and those links also carry that name as published, such as IS_SPECIMEN_TESTED_IN. The SSSOM predicate "matched by stated rule" claims only that the two rows meet the rule.', '',
           f'IRIs: `{SITE}def/<source>/<table>#<column>` (a published column), `{SITE}id/<source>/<table>/<key>` (a row), '
           f'`{SITE}link/...` (a link on a published key), `{SITE}rule/...` (a link by rule), `{SITE}check/<link shape>/<row>` (a Link_Check result). They are identifiers, not dereferenceable, and stable only within a pin; this is not a general RDF representation of the CDISC standards. '
           'NCIt concepts keep NCI\'s own IRIs (http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#C...).', '',
           f'What each class and property means: [vocabulary.ttl]({SITE}schema/vocabulary.ttl) (RDFS, from the LinkML schema: '
           'every table as a class, every column as a property labelled with its published column name, every link with its description and rule; '
           'where a publisher describes a table or column, its text verbatim as rdfs:comment, with the document as dcterms:source).', '',
           f'Machine-readable description of all of this: [catalog.ttl]({SITE}catalog.ttl) (DCAT + VoID: files, licences, checksums, linksets).', '',
           f'Pin set (dcat:version of the catalogue): {pin_set(pins)}. A release is a git tag of this pin set; the IRIs are stable only within it. '
           f'Each release has one download, the published graphs of its tag with catalog.ttl as one .tar.gz, on [GitHub releases]({REPO}/releases).', '',
           '## Which graph and vocabulary for which task', '',
           f'The COSMoS export is there in two shapes, with the same facts. [cosmos.ttl]({SITE}base/cosmos/cosmos.ttl), the base graph: one property per published column '
           '(`def/cosmos/<table>#<column>`; for the Dataset Specializations `ds:vlm_group_id`, `ds:domain`, `ds:short_name`, `ds:bc_id`, `ds:sdtm_variable`, '
           '`ds:assigned_term`, `ds:assigned_value`, `ds:value_list`, `ds:codelist`, `ds:mandatory_variable`, `ds:mandatory_value`, `ds:nsv_flag` and the others), '
           'one node per row (a Dataset Specialization is one row per variable), the cell text unchanged, a multi-value cell one literal ("mg/dL;g/L;mmol/L"). '
           f'[cosmos-model.ttl]({SITE}linked/cosmos-model.ttl): the same export in COSMoS\'s authored model, with COSMoS\'s own IRIs (`csdtm:`, the SDTM model: a Dataset Specialization '
           'as one node with `csdtm:datasetSpecializationId`, `csdtm:shortName`, `csdtm:biomedicalConceptId` and `csdtm:variables` to its variable rows; `cbc:`, the BC model: '
           '`cbc:dataElementConcepts`, `cbc:coding`), a multi-value cell one triple per part (`csdtm:valueList`).', '',
           'Use the base properties to select or return cells as published (specimen, category, method, units, LOINC code, value lists); use the COSMoS model terms for the structure '
           '(a Dataset Specialization and its variables, a BC and its Data Element Concepts). Do not query both for the same fact: each fact then comes back twice, and a SELECT soon '
           'reaches the 500-row limit of the MCP server. SDTM CT (`ct:`) and NCIt (`nci:`) have one shape, the base graph. Every column property is in vocabulary.ttl with its '
           'published column name as rdfs:label.', '',
           f'Prefixes: the block at the top of the [cookbook README]({REPO}/tree/main/examples/cookbook). The two queries below use `ds:`; `csdtm:` is the COSMoS SDTM model:', '',
           '```sparql',
           'PREFIX ds:    <https://kerfors.github.io/cdisc-for-all/def/cosmos/cdisc_sdtm_dataset_specializations_latest#>',
           'PREFIX csdtm: <https://www.cdisc.org/cosmos/sdtm_v1.0/>',
           '```', '',
           'Common tasks:', '',
           '- Find a test by text: MCP tool `find_test`, or cookbook recipe 01.',
           '- Is there a CT term, a BC or a Dataset Specialization for a text (or none)? MCP tool `search`, or cookbook recipe 15 (from a clone: `python examples/search_text.py "text"`): every cell of SDTM CT CDISC Submission Value, CDISC Synonym(s) and NCI Preferred Term, COSMoS bc_short_name and bc_synonyms, Dataset Specialization short_name and NCIt FLAT synonyms that contains the text, with its table, column and code. No row means not found in those columns in the pinned release. The match is a substring: also try a word or an abbreviation alone.',
           '- The Dataset Specializations of a test, with the values each sets (specimen, category, method, units, LOINC code): MCP tool `dss_summary` with the test\'s C-code, '
           'or cookbook recipe 14: the Specializations whose --TESTCD row assigns the test. `dss_summary` with `by="bc"`, or recipe 13, also takes the route '
           'through the BC, which adds for example GLUCPE to GLUC. By the test code cell alone, in the base graph (the Specializations whose --TESTCD row assigns GLUC):', '',
           '```sparql',
           'SELECT ?vlm_group_id ?domain ?short_name WHERE {',
           '    ?r ds:assigned_value "GLUC" ; ds:sdtm_variable ?v ; ds:domain ?domain ;',
           '       ds:vlm_group_id ?vlm_group_id ; ds:short_name ?short_name .',
           '    FILTER(?v = CONCAT(?domain, "TESTCD"))',
           '} ORDER BY ?vlm_group_id',
           '```', '',
           '- The variables of one Dataset Specialization and their values, in the base graph (cookbook recipe 06 gives all its columns):', '',
           '```sparql',
           'SELECT ?sdtm_variable ?assigned_value ?value_list WHERE {',
           '    ?r ds:vlm_group_id "GLUCPL" ; ds:sdtm_variable ?sdtm_variable .',
           '    OPTIONAL { ?r ds:assigned_value ?assigned_value }',
           '    OPTIONAL { ?r ds:value_list ?value_list }',
           '} ORDER BY ?sdtm_variable',
           '```', '',
           '- The Dataset Specializations of a BC, in the COSMoS model graph: cookbook recipe 05 (`csdtm:biomedicalConceptId`, `csdtm:datasetSpecializationId`, `csdtm:shortName`).',
           '- The whole neighbourhood of a test (its NCIt concept, BC, Data Element Concepts, bound CT terms and Specializations): MCP tool `test_concept`; with `compact=True` '
           'it leaves out the NCIt ancestors, the code-CUI map rows and the NCIt definitions, and returns Turtle with the cookbook prefixes. For mapping work, `dss_summary` is smaller.', '',
           '## Base graphs (one per source, as published)', '']
    for src, pin in pins.items():
        ttl = root / 'base' / src / f'{src}.ttl'
        if pin['access'] == 'public' and ttl.exists():
            out.append(f"- [{src}.ttl]({SITE}base/{src}/{src}.ttl): {pin['title']}, {pin['version']} ({pin['publisher']}). {RIGHTS[src]}")
        else:
            out.append(f"- {src}: {pin['title']}, {pin['version']} ({pin['publisher']}). Not published: {RIGHTS[src]}")
    out += ['', '## Linked layer', '',
            f'- [links.ttl]({SITE}linked/links.ttl): links on published keys.',
            f'- [by-rule.ttl]({SITE}linked/by-rule.ttl): links by a stated rule.',
            f"- [cosmos-model.ttl]({SITE}linked/cosmos-model.ttl): the COSMoS export restated in COSMoS's authored model (COSMoS's own IRIs).",
            f'- [by-rule.sssom.tsv]({SITE}linked/by-rule.sssom.tsv): the links by a rule that matches a general name, as SSSOM.',
            f'- [link-check.ttl]({SITE}linked/link-check.ttl): Link_Check, the SHACL validation report of the link shapes: every reference that does not resolve, and every link to a row with a published marker such as "[RETIRED]"; one sh:ValidationResult per row (sh:focusNode the row, sh:resultPath the column, sh:value the cell as published, sh:sourceShape the link, the reason as a second sh:resultMessage). [Link_Check.xlsx]({SITE}linked/Link_Check.xlsx) is its view, for reading. The results of the links that touch a sign-in source are in a local link-check-signin.ttl, not published.',
            f'- [links.yaml]({REPO}/blob/main/schema/links.yaml): every link as stated (key columns, target columns, rule).', '',
            '## The links (predicate: from table -> to table)', '']
    for s in specs:
        note = ' Built locally (sign-in source).' if {s['domain_source'], s['range_source']} & {'sdtmig', 'sdtm-model', 'sdtmig-fragments'} else ''
        rule = f" Rule: {s['rule']}" if s['rule'] else ''
        if s['unmatched_rule']:
            rule += f" A row without this link is not reported: {s['unmatched_rule']}"
        if s['other_domain_rule']:
            rule += f" {s['other_domain_rule']}"
        if s['named_by_rule']:
            base = next(iter(s['names'].values())).rsplit('/', 1)[0]
            rule += f" {s['named_by_rule']} Predicate: `{base}/<name>`, with <name> one of {', '.join(s['names'])}."
        out.append(f"- `{s['iri']}` ({s['kind']}): {s['domain']} -> {s['range']}. {s['description']}{rule}{note}")
    out += ['', '## Using it', '',
            f'- [Start page]({SITE}) and [example pages]({SITE}examples/pages/): the test concept graph of ten lab tests, Weight, and seven tests from the IS, EG, RE, MB and GF domains; [link map]({SITE}examples/pages/link_map.html); [Link_Check page]({SITE}examples/pages/link_check.html); [Link_Check from release to release]({SITE}examples/pages/link_check_diff.html); [review queries page]({SITE}examples/pages/review_queries.html).',
            f'- [test_concept_graph.rq]({REPO}/blob/main/examples/test_concept_graph.rq): a SPARQL CONSTRUCT from an SDTM CT test C-code to its NCIt concept, the COSMoS BC (with that concept, or of a Dataset Specialization whose --TESTCD row assigns the test), its Data Element Concepts, the bound CT terms and the Specializations. Load the base graphs, links.ttl, by-rule.ttl and cosmos-model.ttl into one store (the examples use Oxigraph).',
            f'- [test_concept.py]({REPO}/blob/main/examples/test_concept.py): runs it per C-code: `python examples/test_concept.py C105585` (needs the full requirements.txt).',
            f'- [cdisc_for_all_mcp.py]({SITE}mcp/cdisc_for_all_mcp.py): a local MCP server (stdio) over the published graphs: find_test, search, test_concept, dss_summary, describe, sparql (read-only); run with `uv run {SITE}mcp/cdisc_for_all_mcp.py`.',
            f'- [Getting_Started.ipynb]({REPO}/blob/main/examples/Getting_Started.ipynb): reads catalog.ttl, loads the published graphs into Oxigraph (one named graph each, SHA-256 checked) and follows one test hop by hop, naming each link.',
            f'- Review queries, SPARQL SELECTs over the same graphs: [review_assigned_value_without_term.rq]({REPO}/blob/main/examples/review_assigned_value_without_term.rq) (Dataset Specialization rows that assign a value with a codelist but no assigned term, and whether SDTM CT marks the codelist extensible); [review_result_scales_valid_values.rq]({REPO}/blob/main/examples/review_result_scales_valid_values.rq), [review_dec_data_type_valid_values.rq]({REPO}/blob/main/examples/review_dec_data_type_valid_values.rq) and [review_dss_valid_values.rq]({REPO}/blob/main/examples/review_dss_valid_values.rq) (BC result_scales, DEC data_type and Dataset Specialization cells against the valid values of the COSMoS curation guidelines, a pinned rule document); [review_required_cells.rq]({REPO}/blob/main/examples/review_required_cells.rq) (BC and Dataset Specialization rows with no value in a column the same guidelines mark Required); [review_findings_topic_assigned_value.rq]({REPO}/blob/main/examples/review_findings_topic_assigned_value.rq) (a --TESTCD Topic row without an assigned value) and [review_lowest_level_bc_without_dec.rq]({REPO}/blob/main/examples/review_lowest_level_bc_without_dec.rq) (a BC that is the parent of no BC and has no Data Element Concept), from the Curation Principles of the same guidelines. Their answers are not published content: a row is a place to look, not a finding of this repository.',
            f'- [SPARQL cookbook]({REPO}/tree/main/examples/cookbook): seventeen SPARQL SELECTs, one question each (find a test, its BC, the BC hierarchy, its Data Element Concepts, its Dataset Specializations and their variables, permitted values and relationships, non-standard variables, codelist terms, the codelists of a concept, an NCIt concept, the Dataset Specializations of a test with the values they set, by the BC or by the test code, one search over CT terms, BCs and Dataset Specializations, the test codes of an instrument with their BCs, the LOINC codes of BCs and Dataset Specializations), each naming the links it follows, with its result in results/; it opens with the prefix block and the patterns for the percent-encoded IRIs.', '',
            '## Optional', '',
            f'- [README]({REPO}#readme): rules, sources, pins, licences.',
            f'- [CHANGES]({REPO}/blob/main/CHANGES.md): every step and decision.', '']
    return '\n'.join(out)
