"""CI check: the published files of this repository, as they are in the clone.

Only published content: the sign-in graphs (SDTMIG, SDTMIG Appendix D, SDTM Model) and the
-signin link files are not in the repository, so nothing here reads them. Run by
.github/workflows/ci.yml on every push and pull request, after `pip install -r requirements.txt`;
examples/cookbook/run.py runs as a separate step.

1. Catalogue: every distribution in catalog.ttl is a file of this clone with the SHA-256 that
   catalog.ttl gives.
2. Base graphs: each published base graph conforms to its structural SHACL shapes
   (schema/shacl/<source>.shacl.ttl).
3. Link_Check: the link shapes over the published base graphs and link graphs give the results
   that linked/link-check.ttl publishes, triple for triple. Left out, by rule: a link whose
   `unless` names a link that touches a sign-in source, since without the sign-in graphs every
   row it would skip looks unlinked. The structure of the link graphs themselves is not
   checked here; a link graph is made by linked/Make_Links.ipynb, which needs the sign-in graphs.

Run from the repository root:

    python checks/ci_check.py
"""

import hashlib
import json
import sys
from pathlib import Path

import pyshacl
from rdflib import RDF, Graph, URIRef

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from cfa import NS, SCHEMA_DIR
from cfa.link import SH, link_check_graph, link_shapes, load_links

SIGNIN = {'sdtmig', 'sdtmig-fragments', 'sdtm-model'}
CATALOG_QUERY = '''
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX spdx: <http://spdx.org/rdf/terms#>
SELECT ?url ?sha256 WHERE {
    ?d a dcat:Distribution ;
       dcat:downloadURL ?url ;
       spdx:checksum/spdx:checksumValue ?sha256 .
} ORDER BY ?url'''


def check_catalog():
    catalog = Graph().parse(REPO_ROOT / 'catalog.ttl')
    rows = list(catalog.query(CATALOG_QUERY))
    if not rows:
        sys.exit('catalog.ttl: no distribution with a SHA-256')
    for url, sha in rows:
        if not str(url).startswith(NS):
            sys.exit(f'catalog.ttl: {url} is not under {NS}')
        rel = str(url)[len(NS):].replace('%20', ' ')
        path = REPO_ROOT / rel
        if not path.is_file():
            sys.exit(f'catalog.ttl lists {rel}: not in the repository')
        if hashlib.sha256(path.read_bytes()).hexdigest() != str(sha):
            sys.exit(f'{rel}: SHA-256 is not the one catalog.ttl gives')
    print(f'1. catalogue: {len(rows)} files, each with the SHA-256 catalog.ttl gives')


def check_base_graphs():
    pins = json.loads((REPO_ROOT / 'Reference_Versions.json').read_text(encoding='utf-8'))
    public = [src for src, pin in pins.items() if pin['access'] == 'public']
    data = Graph()
    for src in public:
        g = Graph().parse(REPO_ROOT / 'base' / src / f'{src}.ttl')
        conforms, _, report = pyshacl.validate(g, shacl_graph=Graph().parse(SCHEMA_DIR / 'shacl' / f'{src}.shacl.ttl'))
        if not conforms:
            sys.exit(f'base/{src}/{src}.ttl does not conform to schema/shacl/{src}.shacl.ttl:\n{report}')
        print(f'2. base/{src}/{src}.ttl: conforms to schema/shacl/{src}.shacl.ttl')
        data += g
    return data


def check_link_check(data):
    for part in ('links', 'by-rule'):
        data.parse(REPO_ROOT / 'linked' / f'{part}.ttl')
    specs = load_links(SCHEMA_DIR / 'links.yaml')
    signin_links = {s['name'] for s in specs if {s['domain_source'], s['range_source']} & SIGNIN}
    published = [s for s in specs if s['name'] not in signin_links]
    kept = [s for s in published if not set(s['unless'] or []) & signin_links]
    left_out = [s['name'] for s in published if s not in kept]
    conforms, report, _ = pyshacl.validate(data, shacl_graph=link_shapes(kept), advanced=True, inplace=True)
    names = {s['name'] for s in kept}
    recomputed = link_check_graph(report, data, kept, 'link-check', names)
    # the published report, restricted to the results of the kept links
    shapes = set()
    for s in kept:
        shapes |= {URIRef(s['shape']), URIRef(s['shape'] + '-ambiguous'), URIRef(s['shape'] + '-flagged'), URIRef(s['shape'] + '-other-domain')}
    pub = Graph().parse(REPO_ROOT / 'linked' / 'link-check.ttl')
    results = {r for r in pub.subjects(RDF.type, SH.ValidationResult) if pub.value(r, SH.sourceShape) in shapes}
    rep = URIRef(f'{NS}check/link-check')
    expected = {(s, p, o) for s, p, o in pub if s in results or (s == rep and p == SH.result and o in results)}
    expected.add((rep, RDF.type, SH.ValidationReport))
    got = {t for t in recomputed if t[1] != SH.conforms}
    if got != expected:
        sys.exit(f'linked/link-check.ttl: the link shapes over the published graphs give other results '
                 f'({len(got - expected)} triples only recomputed, {len(expected - got)} only published)')
    print(f'3. linked/link-check.ttl: {len(results)} results of {len(kept)} links recomputed, the same triples; '
          f'left out (unless names a sign-in link): {", ".join(left_out) or "none"}')


def main():
    check_catalog()
    data = check_base_graphs()
    check_link_check(data)


if __name__ == '__main__':
    main()
