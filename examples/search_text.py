"""Is there a CT term, a BC or a Dataset Specialization for this text? Cookbook recipe 15 for one
text, from a clone, with no MCP server.

    python examples/search_text.py "Borg CR10"

Reads the three published base graphs the recipe uses (SDTM CT, COSMoS, NCIt FLAT), each checked against
the SHA-256 that catalog.ttl gives, and prints the result as tab-separated rows: one per published
cell of the seven searched columns that contains the text (case-insensitive). No row means no such
cell in the pinned release (the recipe's header says what is and is not searched). Needs pyoxigraph
(requirements.txt)."""
import hashlib
import re
import sys
from pathlib import Path

from pyoxigraph import QueryResultsFormat, RdfFormat, Store

REPO_ROOT = Path(__file__).resolve().parent.parent
QUERY = REPO_ROOT / 'examples' / 'cookbook' / '15_search_text.rq'
GRAPHS = ['base/sdtm-ct/sdtm-ct.ttl', 'base/cosmos/cosmos.ttl', 'base/ncit-flat/ncit-flat.ttl']
SITE = 'https://kerfors.github.io/cdisc-for-all/'
VALUES = re.compile(r'VALUES \?text \{ "[^"]*" \}')
SHA = '''
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX spdx: <http://spdx.org/rdf/terms#>
SELECT ?sha256 WHERE {{ ?d dcat:downloadURL <{url}> ; spdx:checksum/spdx:checksumValue ?sha256 }}'''


def query_for(text):
    """Recipe 15 with the text in its VALUES line, as a SPARQL string literal."""
    literal = text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')
    rq = QUERY.read_text(encoding='utf-8')
    if len(VALUES.findall(rq)) != 1:
        raise ValueError(f'{QUERY.name}: expected one line VALUES ?text {{ "..." }}')
    return VALUES.sub(lambda m: f'VALUES ?text {{ "{literal}" }}', rq)


def load_store():
    catalog = Store()
    catalog.load(path=str(REPO_ROOT / 'catalog.ttl'), format=RdfFormat.TURTLE, base_iri=SITE)
    store = Store()
    for g in GRAPHS:
        path = REPO_ROOT / g
        shas = [r['sha256'].value for r in catalog.query(SHA.format(url=SITE + g))]
        if len(shas) != 1:
            raise ValueError(f'{g}: catalog.ttl gives {len(shas)} SHA-256 values, expected one')
        if hashlib.sha256(path.read_bytes()).hexdigest() != shas[0]:
            raise ValueError(f'{g}: SHA-256 is not the one catalog.ttl lists')
        store.bulk_load(path=str(path), format=RdfFormat.TURTLE)
    return store


def main():
    if len(sys.argv) != 2 or not sys.argv[1]:
        sys.exit(__doc__)
    text = sys.argv[1]
    result = load_store().query(query_for(text))
    print(result.serialize(format=QueryResultsFormat.TSV).decode('utf-8'), end='')


if __name__ == '__main__':
    main()
