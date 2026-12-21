"""The Link_Check page: one HTML page from linked/link-check.ttl (the SHACL validation report)
and schema/links.yaml. Per link: what it states (key columns, target, rule) and its results,
one row per result, with the reason as the report gives it. A view of the published report for
reading in a browser; it adds nothing. No sign-in content (link-check-signin.ttl is not read).

    python examples/link_check_page.py
    python examples/link_check_page.py --out examples/pages/link_check.html"""
import argparse
import html
import json
import sys
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from pyoxigraph import RdfFormat, Store  # noqa: E402
from rdflib import RDF, Graph, URIRef  # noqa: E402

from cfa.link import SH, flag_result, load_links, other_domain_result  # noqa: E402
from cfa.rule import property_iri, row_iri_prefix  # noqa: E402

LINKS = REPO_ROOT / 'schema' / 'links.yaml'
CHECK = REPO_ROOT / 'linked' / 'link-check.ttl'
ID = 'https://kerfors.github.io/cdisc-for-all/id/'
# Published columns shown per result line where the key columns other than the last do not say enough
MAX_LISTED = 10
# The pinned version of each source: a result is about that release of the target table
VERSIONS = {k: v['version'] for k, v in json.loads((REPO_ROOT / 'Reference_Versions.json').read_text(encoding='utf-8')).items()}
SHOWN = {'cosmos relationship object': ['subject', 'linking_phrase', 'predicate_term']}

STYLE = """
body { font-family: system-ui, sans-serif; margin: 2em auto; max-width: 75em; padding: 0 1em; color: #222; }
h1 { font-size: 1.5em; } h2 { font-size: 1.15em; margin-top: 2em; border-bottom: 1px solid #ccc; }
table { border-collapse: collapse; width: 100%; font-size: 0.88em; margin: 0.5em 0 1em; }
th, td { border: 1px solid #ddd; padding: 0.25em 0.5em; text-align: left; vertical-align: top; }
th { background: #f3f3f3; } td.n { text-align: right; } code { font-size: 0.95em; }
p.rule { font-size: 0.9em; color: #444; } .muted { color: #666; }
h3 { font-size: 1em; margin: 1.5em 0 0.2em; } p.where { font-size: 0.9em; margin: 0.2em 0; }
"""


def results(specs):
    """The results of the report: per result its link spec, the result kind, the row (focus node),
    the value, and the reason (the sh:resultMessage that is not the link-name message)."""
    by_shape = {URIRef(s['shape']): (s, 'no link') for s in specs}
    by_shape.update({URIRef(s['shape'] + '-ambiguous'): (s, 'more target rows than keys') for s in specs if s['targets'] == 'all'})
    by_shape.update({URIRef(s['shape'] + '-flagged'): (s, flag_result(s)) for s in specs if s['flag']})
    by_shape.update({URIRef(s['shape'] + '-other-domain'): (s, other_domain_result(s)) for s in specs if s['other_domain']})
    g = Graph().parse(CHECK)
    out = []
    for r in g.subjects(RDF.type, SH.ValidationResult):
        shape = g.value(r, SH.sourceShape)
        if shape not in by_shape:
            raise ValueError(f'{r}: not from a link shape in links.yaml')
        spec, result = by_shape[shape]
        messages = [str(m) for m in g.objects(r, SH.resultMessage) if not str(m).startswith(spec['name'] + ':')]
        if len(messages) != 1:
            raise ValueError(f'{r}: expected one reason message, found {len(messages)}')
        out.append((spec['name'], result, str(g.value(r, SH.focusNode)), str(g.value(r, SH.value)), messages[0]))
    return sorted(out)


def row_id(iri):
    if not iri.startswith(ID):
        raise ValueError(f'{iri}: not a row IRI')
    return iri[len(ID):]


def store_of(sources):
    """The base graphs of the given sources in one store (published sources only)."""
    store = Store()
    for source in sorted(sources):
        store.bulk_load(path=str(REPO_ROOT / 'base' / source / f'{source}.ttl'), format=RdfFormat.TURTLE)
    return store


def one(store, node, prop):
    """The value of a published column of a row, or '' (an empty cell gives no triple)."""
    for (v,) in store.query(f'SELECT ?v WHERE {{ <{node}> <{prop}> ?v }}'):
        return v.value
    return ''


def grouped(spec, found, store):
    """One link's results grouped by Value. Per Value: the rows of the target table that have the
    Value in the last target column (counted by the first target column when there are more, up to
    MAX_LISTED of them; for a link whose rule makes the key from the row or that splits the cell,
    the reasons the report gives instead), then
    one line per result and the published columns in shown(spec), listing the rows that give it:
    their key after the table, under its first part (the short_name, where the table has one, on hover).
    The target table is named with its pinned version; package_date is shown where the table has it."""
    e = html.escape
    col = lambda c: property_iri(spec['domain_source'], spec['domain'], c)  # noqa: E731
    tcol = lambda c: property_iri(spec['range_source'], spec['range'], c)  # noqa: E731
    prefix = row_iri_prefix(spec['domain_source'], spec['domain'])
    has_name = bool(store.query(f'ASK {{ ?r <{col("short_name")}> ?v }}'))
    has_date = bool(store.query(f'ASK {{ ?r <{col("package_date")}> ?v }}'))
    cols = shown(spec) + (['package_date'] if has_date else [])
    rng = f'{e(spec["range"])} ({e(VERSIONS[spec["range_source"]])})'
    target, last = spec['target'], spec['target'][-1]
    by_value = {}
    reasons = {}
    for result, node, value, reason in found:
        by_value.setdefault(value, []).append((result, node))
        reasons.setdefault(value, set()).add(reason)
    what = ('the reason the report gives' if spec['rule_function'] or spec['separator'] is not None else
            f'the rows of {rng} that have the Value as {e(last)}')
    parts = [f'<p>Grouped by Value: {len(by_value)} values. Under each: {what}, then one line per result' + (f' and {e(", ".join(cols))}' if cols else '')
             + ', with the rows that give the Value.</p>']
    for value, items in sorted(by_value.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        parts.append(f'<h3 id="{e(spec["name"])}:{e(value)}">{e(value)} <span class="muted">({len(items)})</span></h3>')
        lit = json.dumps(value)
        if spec['rule_function'] or spec['separator'] is not None:
            where = f'In {rng}: ' + ' '.join(e(r) for r in sorted(reasons[value]))
        elif len(target) == 1:
            n = len(list(store.query(f'SELECT ?r WHERE {{ ?r <{tcol(last)}> {lit} }}')))
            where = (f'{n} row{"s" if n != 1 else ""} of {rng} with {e(last)} "{e(value)}".' if n
                     else f'No row of {rng} has {e(last)} "{e(value)}".')
        else:
            q = (f'SELECT ?a (COUNT(DISTINCT ?r) AS ?n) WHERE {{ ?r <{tcol(last)}> {lit} . '
                 f'OPTIONAL {{ ?r <{tcol(target[0])}> ?a0 }} BIND(COALESCE(?a0, "") AS ?a) }} GROUP BY ?a ORDER BY ?a')
            counts = [(a.value, int(n.value)) for a, n in store.query(q)]
            if not counts:
                where = f'No row of {rng} has {e(last)} "{e(value)}".'
            elif len(counts) > MAX_LISTED:
                where = (f'{sum(n for a, n in counts)} rows of {rng} with {e(last)} "{e(value)}", '
                         f'in {len(counts)} distinct {e(target[0])}.')
            else:
                where = (f'Rows of {rng} with {e(last)} "{e(value)}", by {e(target[0])}: '
                         + '; '.join(f'{e(a) or "(empty)"}: {n}' for a, n in counts) + '.')
        parts.append(f'<p class="where">{where}</p>')
        lines = {}
        for result, node in items:
            key = [unquote(k) for k in node[len(prefix):].split('/')]
            name = one(store, node, col('short_name')) if has_name else ''
            line = (result,) + tuple(one(store, node, col(c)) for c in cols)
            lines.setdefault(line, []).append((key[0], '/'.join(key[1:]), name))
        parts.append('<table><tr><th>Result</th>' + ''.join(f'<th>{e(c)}</th>' for c in cols)
                     + '<th>Rows (key after the table, by its first part)</th></tr>')
        for line, keys in sorted(lines.items()):
            firsts = {}
            for first, rest, name in sorted(set(keys)):
                label = f'<span title="{e(name)}">{e(rest)}</span>' if name else e(rest)
                firsts.setdefault(first, []).append(label if rest else e(first))
            listed = '<br>'.join(f'{e(f)} ({len(ls)}): ' + ', '.join(ls) if ls != [e(f)] else e(f)
                                 for f, ls in firsts.items())
            parts.append('<tr>' + ''.join(f'<td>{e(x)}</td>' for x in line) + f'<td>{listed}</td></tr>')
        parts.append('</table>')
    return parts


def shown(spec):
    """The published columns shown per result line: as listed in SHOWN, else the link's key
    columns other than the last (the last is the Value)."""
    return SHOWN.get(spec['name'], spec['columns'][:-1])


def page(specs, rows, store):
    e = html.escape
    by_link = {}
    for name, result, node, value, reason in rows:
        by_link.setdefault(name, []).append((result, node, value, reason))
    parts = ['<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">',
             '<title>cdisc-for-all: Link_Check</title>', f'<style>{STYLE}</style></head><body>',
             '<h1>Link_Check</h1>',
             f'<p>Every place where a stated link does not resolve, as published in <code>linked/link-check.ttl</code> '
             f'(a SHACL validation report): {len(rows)} results. A result reports what was looked for and not found; '
             'it states no cause and repairs nothing. Per link the results are grouped by Value; a row is named by its key '
             '(its IRI after the table). '
             'Links that start from or end at a sign-in source are not shown.</p>',
             '<table><tr><th>Link</th><th>Kind</th><th>Result</th><th class="n">Rows</th><th class="n">Values</th></tr>']
    for s in specs:
        counts, values = {}, {}
        for result, node, value, reason in by_link.get(s['name'], []):
            counts[result] = counts.get(result, 0) + 1
            values.setdefault(result, set()).add(value)
        for result, n in sorted(counts.items()):
            parts.append(f'<tr><td><a href="#{e(s["name"])}">{e(s["name"])}</a></td><td>{e(s["kind"])}</td>'
                         f'<td>{e(result)}</td><td class="n">{n}</td><td class="n">{len(values[result])}</td></tr>')
    parts.append('</table>')
    for s in specs:
        found = by_link.get(s['name'], [])
        if not found:
            continue
        parts.append(f'<h2 id="{e(s["name"])}">{e(s["name"])} <span class="muted">({e(s["kind"])}, {len(found)})</span></h2>')
        parts.append(f'<p>{e(s["description"])}</p>')
        parts.append(f'<p class="rule">From {e(s["domain"])} [{e(", ".join(s["columns"]))}] to {e(s["range"])} '
                     f'[{e(", ".join(s["target"]))}].' + (f' Rule: {e(s["rule"])}' if s['rule'] else '') + '</p>')
        parts.extend(grouped(s, found, store))
    parts.append('</body></html>\n')
    return '\n'.join(parts)


def main():
    parser = argparse.ArgumentParser(description='The Link_Check page from link-check.ttl.')
    parser.add_argument('--out', type=Path, default=REPO_ROOT / 'examples' / 'output' / 'link_check.html')
    args = parser.parse_args()
    specs = [s for s in load_links(LINKS)]
    rows = results(specs)
    named = {name for name, *_ in rows}
    store = store_of({x for s in specs if s['name'] in named for x in (s['domain_source'], s['range_source'])})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page(specs, rows, store), encoding='utf-8')
    print(f'{len(rows)} results -> {args.out}')


if __name__ == '__main__':
    main()
