# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp==2.3.0", "pyoxigraph==0.5.13"]
# ///
"""cdisc-for-all as an MCP server (stdio), for an AI assistant.

Reads catalog.ttl from the GitHub Pages site, downloads the published graphs it lists (the vocabulary
included) to
~/cdisc-for-all-data/ (again only when a SHA-256 differs; a file whose SHA-256 is not the
catalogue's stops the server) and loads them into Oxigraph, one named graph per dataset. Only
published content: the sign-in sources (SDTMIG, SDTM Model) and their links are not in it.

Tools: find_test, search, test_concept, dss_summary, describe, sparql. Resources: llms.txt, catalog.ttl,
schema/vocabulary.ttl, schema/links.yaml. Every answer is triples or cells of the graphs,
as published; nothing is added.

Run:  uv run https://kerfors.github.io/cdisc-for-all/mcp/cdisc_for_all_mcp.py
or, in a venv with mcp==2.3.0 and pyoxigraph==0.5.13:  python cdisc_for_all_mcp.py
"""
import hashlib
import re
import sys
import urllib.request
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pyoxigraph import NamedNode, QueryBoolean, QuerySolutions, RdfFormat, Store, serialize

SITE = 'https://kerfors.github.io/cdisc-for-all/'
DATA = Path.home() / 'cdisc-for-all-data'
CT = 'https://kerfors.github.io/cdisc-for-all/def/sdtm-ct/SDTM%20Terminology#'
MAX_ROWS = 500
NCIT = 'http://ncicb.nci.nih.gov/xml/owl/EVS/Thesaurus.owl#'
NCIT_PARENTS = 'https://kerfors.github.io/cdisc-for-all/link/ncit-flat/Thesaurus#parents'
NCIT_DEFINITION = 'https://kerfors.github.io/cdisc-for-all/def/ncit-flat/Thesaurus#definition'
CUI_ROW = 'https://kerfors.github.io/cdisc-for-all/id/nci-code-cui-map/'
CUI_CODE = 'https://kerfors.github.io/cdisc-for-all/link/nci-code-cui-map/nci_code_cui_map#code'
# The prefix block of the SPARQL cookbook (examples/cookbook/README.md), and ncit: for NCI's own IRIs.
PREFIXES = {
    'ct': 'https://kerfors.github.io/cdisc-for-all/def/sdtm-ct/SDTM%20Terminology#',
    'ctl': 'https://kerfors.github.io/cdisc-for-all/link/sdtm-ct/SDTM%20Terminology#',
    'nci': 'https://kerfors.github.io/cdisc-for-all/def/ncit-flat/Thesaurus#',
    'ncil': 'https://kerfors.github.io/cdisc-for-all/link/ncit-flat/Thesaurus#',
    'bc': 'https://kerfors.github.io/cdisc-for-all/def/cosmos/cdisc_biomedical_concepts_latest#',
    'bcl': 'https://kerfors.github.io/cdisc-for-all/link/cosmos/cdisc_biomedical_concepts_latest#',
    'bch': 'https://kerfors.github.io/cdisc-for-all/def/cosmos/cdisc_biomedical_concepts_hierarchy_latest#',
    'bchl': 'https://kerfors.github.io/cdisc-for-all/link/cosmos/cdisc_biomedical_concepts_hierarchy_latest#',
    'ds': 'https://kerfors.github.io/cdisc-for-all/def/cosmos/cdisc_sdtm_dataset_specializations_latest#',
    'dsl': 'https://kerfors.github.io/cdisc-for-all/link/cosmos/cdisc_sdtm_dataset_specializations_latest#',
    'dsr': 'https://kerfors.github.io/cdisc-for-all/rule/cosmos/cdisc_sdtm_dataset_specializations_latest#',
    'cui': 'https://kerfors.github.io/cdisc-for-all/def/nci-code-cui-map/nci_code_cui_map#',
    'cuil': 'https://kerfors.github.io/cdisc-for-all/link/nci-code-cui-map/nci_code_cui_map#',
    'nsv': 'https://kerfors.github.io/cdisc-for-all/def/nsv-registry/Approved%20NSVs-alpha#',
    'cbc': 'https://www.cdisc.org/cosmos/biomedical_concept_v1.0',
    'csdtm': 'https://www.cdisc.org/cosmos/sdtm_v1.0/',
    'ncit': NCIT,
}

CATALOG_QUERY = '''
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX void: <http://rdfs.org/ns/void#>
PREFIX spdx: <http://spdx.org/rdf/terms#>
SELECT ?dataset ?url ?sha256 WHERE {
    ?dataset a void:Dataset ; dcat:distribution ?d .
    ?d dcat:mediaType <https://www.iana.org/assignments/media-types/text/turtle> ;
       dcat:downloadURL ?url ;
       spdx:checksum/spdx:checksumValue ?sha256 .
} ORDER BY ?dataset'''


def fetch(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


_store = None


def store():
    """The published graphs in one store, loaded on first use."""
    global _store
    if _store is not None:
        return _store
    DATA.mkdir(exist_ok=True)
    catalog = Store()
    catalog.load(fetch(SITE + 'catalog.ttl'), format=RdfFormat.TURTLE, base_iri=SITE)
    s = Store()
    for row in catalog.query(CATALOG_QUERY):
        url, sha = row['url'].value, row['sha256'].value
        path = DATA / url[len(SITE):].replace('/', '__')
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            path.write_bytes(fetch(url))
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ToolError(f'{url}: SHA-256 is not the one catalog.ttl lists')
        s.bulk_load(path=str(path), format=RdfFormat.TURTLE, to_graph=NamedNode(row['dataset'].value))
        print(f'loaded {url[len(SITE):]}', file=sys.stderr)
    _store = s
    return s


def query(text):
    return store().query(text, use_default_graph_as_union=True)


def table(result):
    """A SELECT result as tab-separated text: header, then one row per solution (at most MAX_ROWS)."""
    names = [v.value for v in result.variables]
    lines = ['\t'.join(names)]
    for i, sol in enumerate(result):
        if i == MAX_ROWS:
            lines.append(f'(stopped at {MAX_ROWS} rows)')
            break
        lines.append('\t'.join('' if sol[n] is None else sol[n].value for n in names))
    return '\n'.join(lines)


def ntriples(triples):
    out = [f'{t.subject} {t.predicate} {t.object} .' for t in triples]
    return '\n'.join(sorted(out))


server = MCPServer(
    name='cdisc-for-all',
    instructions=('CDISC and NCIt content as published, linked (https://kerfors.github.io/cdisc-for-all/). '
                  'Every value is a cell as its source publishes it; links rest on a published key or a stated rule; '
                  'what does not resolve is reported in Link_Check, not repaired. Do not present an inference as published content. '
                  'Read the resource llms.txt first. The first tool call downloads and loads the graphs (about 160 MB, once).'),
)


@server.tool()
def find_test(text: str) -> str:
    """SDTM CT term rows whose CDISC Submission Value, CDISC Synonym(s) or NCI Preferred Term contains
    the text (case-insensitive), with their Code and codelist. Test terms are in codelists such as
    Laboratory Test Code / Laboratory Test Name. Use a Code with test_concept."""
    needle = text.replace('\\', '\\\\').replace('"', '\\"')
    return table(query(f'''
SELECT ?code ?codelist_name ?submission_value ?nci_preferred_term ?row WHERE {{
    ?row <{CT}Code> ?code ; <{CT}Codelist%20Code> ?cl ; <{CT}Codelist%20Name> ?codelist_name ;
         <{CT}CDISC%20Submission%20Value> ?submission_value .
    OPTIONAL {{ ?row <{CT}NCI%20Preferred%20Term> ?nci_preferred_term }}
    OPTIONAL {{ ?row <{CT}CDISC%20Synonym%28s%29> ?syn }}
    FILTER(CONTAINS(LCASE(?submission_value), LCASE("{needle}")) || CONTAINS(LCASE(COALESCE(?syn, "")), LCASE("{needle}"))
           || CONTAINS(LCASE(COALESCE(?nci_preferred_term, "")), LCASE("{needle}")))
}} ORDER BY ?codelist_name ?submission_value'''))


@server.tool()
def search(text: str) -> str:
    """Is there a CT term, a BC or a Dataset Specialization for this text? Every published cell that
    contains the text (case-insensitive), in one call over seven columns: SDTM CT CDISC Submission
    Value, CDISC Synonym(s) and NCI Preferred Term; COSMoS BC hierarchy bc_short_name and
    bc_synonyms; COSMoS Dataset Specialization short_name; NCIt FLAT synonyms (one cell per concept,
    names separated by "|"). One row per matched cell: table, column, cell, for an NCIt synonyms cell
    matched_name (each name of the cell, split at "|", that contains the text, one row per name),
    the code of its row (SDTM CT Code, bc_id, vlm_group_id or NCIt code), and the codelist or the domain and bc_id,
    or for a BC hierarchy row its bc_short_name (a retired BC ends in "[RETIRED]")
    (examples/cookbook/15_search_text.rq). Tab-separated rows.
    No row: no cell of these columns contains the text, in the pinned release (NCIt is carried for
    the concepts in scope). The match is a substring of the text as given: also search a word or
    an abbreviation alone before reading no row as absence."""
    if not text:
        raise ToolError('text is empty')
    literal = text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')
    rq = fetch(SITE + 'examples/cookbook/15_search_text.rq').decode('utf-8')
    rq, n = re.subn(r'VALUES \?text \{ "[^"]*" \}', lambda m: f'VALUES ?text {{ "{literal}" }}', rq)
    if n != 1:
        raise ToolError('15_search_text.rq: expected one line VALUES ?text { "..." }')
    out = table(query(rq))
    if '\n' not in out:
        out += '\n(no row: no cell of the seven searched columns contains the text, in the pinned release)'
    return out


@server.tool()
def test_concept(code: str, compact: bool = False) -> str:
    """The test concept graph of an SDTM CT test term, by its C-code (e.g. C105585, Glucose): the test
    terms and their NCIt concept with ancestors; the COSMoS BC with that concept, and the BC of a Dataset
    Specialization whose --TESTCD row assigns the test, with their parents and Data Element Concepts; the CT terms Dataset Specializations bind to them; the Specializations. N-Triples,
    every triple as in the graphs (examples/test_concept_graph.rq).
    compact=True leaves out the NCIt ancestors (the NCIt concepts reached only by the link ncit
    concept to parent, and that link), the NCI code-CUI map rows and the NCIt definition cells, and
    returns the remaining triples as Turtle with the cookbook prefixes. For mapping work (which
    Specializations implement a test, with the specimen, units and LOINC of each), use
    dss_summary first: it is smaller."""
    if not re.fullmatch(r'C\d+', code):
        raise ToolError(f'{code!r} is not a C-code')
    if not bool(query(f'ASK {{ ?t <{CT}Code> "{code}" ; <{CT}Codelist%20Code> ?cl }}')):
        raise ToolError(f'{code}: no SDTM CT term row has this Code')
    rq = fetch(SITE + 'examples/test_concept_graph.rq').decode('utf-8')
    rq, n = re.subn(r'VALUES \?code \{ "C\d+" \}', f'VALUES ?code {{ "{code}" }}', rq)
    if n != 1:
        raise ToolError('test_concept_graph.rq: expected one line VALUES ?code { "C..." }')
    triples = list(query(rq))
    if not compact:
        return ntriples(triples)
    direct = {t.object.value for t in triples
              if t.object.value.startswith(NCIT) and t.predicate.value not in (NCIT_PARENTS, CUI_CODE)}
    kept = [t for t in triples
            if not (t.subject.value.startswith(NCIT) and t.subject.value not in direct)
            and not t.subject.value.startswith(CUI_ROW)
            and t.predicate.value not in (NCIT_PARENTS, NCIT_DEFINITION)]
    return serialize(sorted(kept, key=str), format=RdfFormat.TURTLE, prefixes=PREFIXES).decode('utf-8')


@server.tool()
def dss_summary(code: str, by: Literal['test', 'bc'] = 'test') -> str:
    """The Dataset Specializations of an SDTM CT test term, by its C-code (e.g. C105585, Glucose): one
    row per Specialization and variable that carries a value (assigned_term, assigned_value or
    value_list), with vlm_group_id, domain, short_name and bc_id; the cells as published in the
    COSMoS export. Specimen, category, method, units, LOINC code and the like are there under the
    domain's own variable names (LBSPEC, LBORRESU, LBLOINC, ...).
    by='test' (default) gives the Specializations whose --TESTCD row has the test as its assigned
    term: the ones that implement this test code
    (examples/cookbook/14_dataset_specializations_assigning_test.rq). by='bc' gives the
    Specializations of test_concept, which also takes the route through the test's BC and so adds
    the Specializations of other tests with the same BC
    (examples/cookbook/13_dataset_specializations_of_test.rq). Tab-separated rows."""
    if not re.fullmatch(r'C\d+', code):
        raise ToolError(f'{code!r} is not a C-code')
    if not bool(query(f'ASK {{ ?t <{CT}Code> "{code}" ; <{CT}Codelist%20Code> ?cl }}')):
        raise ToolError(f'{code}: no SDTM CT term row has this Code')
    name = {'test': '14_dataset_specializations_assigning_test.rq',
            'bc': '13_dataset_specializations_of_test.rq'}[by]
    rq = fetch(SITE + 'examples/cookbook/' + name).decode('utf-8')
    rq, n = re.subn(r'VALUES \?code \{ "C\d+" \}', f'VALUES ?code {{ "{code}" }}', rq)
    if n != 1:
        raise ToolError(f'{name}: expected one line VALUES ?code {{ "C..." }}')
    return table(query(rq))


@server.tool()
def describe(iri: str) -> str:
    """Every triple with the IRI as subject, and every triple with it as object (at most 500 each),
    as N-Triples. A row IRI gives its cells and links; a class or property IRI its label, domain,
    range and, for a link, description and rule (the vocabulary graph is loaded too)."""
    node = NamedNode(iri)
    out = query(f'CONSTRUCT {{ <{node.value}> ?p ?o }} WHERE {{ <{node.value}> ?p ?o }} LIMIT {MAX_ROWS}')
    inc = query(f'CONSTRUCT {{ ?s ?p <{node.value}> }} WHERE {{ ?s ?p <{node.value}> }} LIMIT {MAX_ROWS}')
    return ntriples(out) + '\n\n# incoming\n' + ntriples(inc)


@server.tool()
def sparql(query_text: str) -> str:
    """A read-only SPARQL query (SELECT, ASK, CONSTRUCT or DESCRIBE) over the union of the published
    graphs; each graph is also a named graph (its dataset IRI in catalog.ttl). SELECT returns
    tab-separated rows (at most 500), CONSTRUCT/DESCRIBE N-Triples. Prefixes and IRIs: llms.txt."""
    try:
        result = query(query_text)
    except SyntaxError as e:
        raise ToolError(f'SPARQL syntax: {e}') from e
    if isinstance(result, QueryBoolean):
        return str(bool(result)).lower()
    if isinstance(result, QuerySolutions):
        return table(result)
    return ntriples(result)


def _resource(path, mime):
    def read():
        return fetch(SITE + path).decode('utf-8')
    server.resource(SITE + path, name=path, mime_type=mime)(read)


for _path, _mime in [('llms.txt', 'text/plain'), ('catalog.ttl', 'text/turtle'),
                     ('schema/vocabulary.ttl', 'text/turtle'), ('schema/links.yaml', 'text/yaml')]:
    _resource(_path, _mime)


if __name__ == '__main__':
    server.run()
