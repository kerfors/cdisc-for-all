"""The Link_Check page: one HTML page from linked/link-check.ttl (the SHACL validation report)
and schema/links.yaml. Per link: what it states (key columns, target, rule) and its results,
one row per result, with the reason as the report gives it. A view of the published report for
reading in a browser; it adds nothing. No sign-in content (link-check-signin.ttl is not read).

    python examples/link_check_page.py
    python examples/link_check_page.py --out examples/pages/link_check.html"""
import argparse
import html
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from rdflib import RDF, Graph, Literal, URIRef  # noqa: E402

from cfa.link import SH, flag_result, load_links, other_domain_result  # noqa: E402
from cfa.rule import property_iri  # noqa: E402

LINKS = REPO_ROOT / 'schema' / 'links.yaml'
CHECK = REPO_ROOT / 'linked' / 'link-check.ttl'
ID = 'https://kerfors.github.io/cdisc-for-all/id/'
# Links shown grouped by Value: the row columns shown per result row (published columns of the link's table)
GROUPED = {'cosmos relationship object': ['subject', 'linking_phrase', 'predicate_term']}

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


def graph_of(source):
    path = REPO_ROOT / 'base' / source / f'{source}.ttl'
    return Graph().parse(path)


def grouped(spec, found):
    """One link's results grouped by Value. Per Value: where the Value is the last target column
    of a row in the target table (those rows' first target column and their count of distinct
    target keys without the last column), then its result rows with the published columns in GROUPED."""
    e = html.escape
    g = graph_of(spec['domain_source'])
    t = g if spec['range_source'] == spec['domain_source'] else graph_of(spec['range_source'])
    col = lambda c: URIRef(property_iri(spec['domain_source'], spec['domain'], c))  # noqa: E731
    tcol = lambda c: URIRef(property_iri(spec['range_source'], spec['range'], c))  # noqa: E731
    shown = GROUPED[spec['name']]
    by_value = {}
    for result, node, value, reason in found:
        by_value.setdefault(value, []).append((result, node))
    parts = [f'<p>Grouped by Value: {len(by_value)} values. Under each: the rows of {e(spec["range"])} that have the '
             f'Value as {e(spec["target"][-1])} (anywhere in the table), then the rows that give the Value, one line '
             f'per result and {e(", ".join(shown))}.</p>']
    for value, items in sorted(by_value.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        parts.append(f'<h3 id="{e(spec["name"])}:{e(value)}">{e(value)} <span class="muted">({len(items)})</span></h3>')
        keys = {}
        for r in t.subjects(tcol(spec['target'][-1]), Literal(value)):
            k = tuple(str(t.value(r, tcol(c))) for c in spec['target'][:-1])
            keys.setdefault(k[0], set()).add(k)
        if keys:
            where = '; '.join(f'{e(d)} in {len(ks)} distinct {e(", ".join(spec["target"][1:-1]))}'
                              for d, ks in sorted(keys.items()))
            parts.append(f'<p class="where">Rows of {e(spec["range"])} with {e(spec["target"][-1])} "{e(value)}": '
                         f'{e(spec["target"][0])} {where}.</p>')
        else:
            parts.append(f'<p class="where">No row of {e(spec["range"])} has {e(spec["target"][-1])} "{e(value)}".</p>')
        rows = {}
        for result, node in items:
            n = URIRef(node)
            key = (result,) + tuple(str(g.value(n, col(c)) or '') for c in shown)
            rows.setdefault(key, []).append((str(g.value(n, col(spec['columns'][0]))), str(g.value(n, col(spec['columns'][1]))),
                                             str(g.value(n, col('short_name')) or '')))
        parts.append('<table><tr><th>Result</th>' + ''.join(f'<th>{e(c)}</th>' for c in shown)
                     + f'<th>Rows: {e(spec["columns"][1])} (by {e(spec["columns"][0])})</th></tr>')
        for key, dss in sorted(rows.items()):
            doms = {}
            for d, v, name in sorted(dss):
                doms.setdefault(d, []).append(f'<span title="{e(name)}">{e(v)}</span>')
            listed = '<br>'.join(f'{e(d)} ({len(vs)}): ' + ', '.join(vs) for d, vs in doms.items())
            parts.append('<tr>' + ''.join(f'<td>{e(x)}</td>' for x in key) + f'<td>{listed}</td></tr>')
        parts.append('</table>')
    return parts


def page(specs, rows):
    e = html.escape
    by_link = {}
    for name, result, node, value, reason in rows:
        by_link.setdefault(name, []).append((result, node, value, reason))
    parts = ['<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">',
             '<title>cdisc-for-all: Link_Check</title>', f'<style>{STYLE}</style></head><body>',
             '<h1>Link_Check</h1>',
             f'<p>Every place where a stated link does not resolve, as published in <code>linked/link-check.ttl</code> '
             f'(a SHACL validation report): {len(rows)} results. A result reports what was looked for and not found; '
             'it states no cause and repairs nothing. Rows are named by their IRI after <code>id/</code>. '
             'Links that start from or end at a sign-in source are not shown.</p>',
             '<table><tr><th>Link</th><th>Kind</th><th>Result</th><th class="n">Rows</th></tr>']
    for s in specs:
        counts = {}
        for result, *_ in by_link.get(s['name'], []):
            counts[result] = counts.get(result, 0) + 1
        for result, n in sorted(counts.items()):
            parts.append(f'<tr><td><a href="#{e(s["name"])}">{e(s["name"])}</a></td><td>{e(s["kind"])}</td>'
                         f'<td>{e(result)}</td><td class="n">{n}</td></tr>')
    parts.append('</table>')
    for s in specs:
        found = by_link.get(s['name'], [])
        if not found:
            continue
        parts.append(f'<h2 id="{e(s["name"])}">{e(s["name"])} <span class="muted">({e(s["kind"])}, {len(found)})</span></h2>')
        parts.append(f'<p>{e(s["description"])}</p>')
        parts.append(f'<p class="rule">From {e(s["domain"])} [{e(", ".join(s["columns"]))}] to {e(s["range"])} '
                     f'[{e(", ".join(s["target"]))}].' + (f' Rule: {e(s["rule"])}' if s['rule'] else '') + '</p>')
        if s['name'] in GROUPED:
            parts.extend(grouped(s, found))
            continue
        parts.append('<table><tr><th>Result</th><th>Row</th><th>Value</th><th>Reason</th></tr>')
        for result, node, value, reason in found:
            parts.append(f'<tr><td>{e(result)}</td><td><code>{e(row_id(node))}</code></td>'
                         f'<td>{e(value)}</td><td>{e(reason)}</td></tr>')
        parts.append('</table>')
    parts.append('</body></html>\n')
    return '\n'.join(parts)


def main():
    parser = argparse.ArgumentParser(description='The Link_Check page from link-check.ttl.')
    parser.add_argument('--out', type=Path, default=REPO_ROOT / 'examples' / 'output' / 'link_check.html')
    args = parser.parse_args()
    specs = [s for s in load_links(LINKS)]
    rows = results(specs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page(specs, rows), encoding='utf-8')
    print(f'{len(rows)} results -> {args.out}')


if __name__ == '__main__':
    main()
