"""Link_Check from one release to another: one HTML page that compares linked/link-check.ttl
(the SHACL validation report) at two git refs, for example two release tags. Per link: the
results only in the old report, the results only in the new report, and the results in both
whose shape, Value or reason differ. For each result only in one report, whether its row is in
the base graph of the other ref. The page names both refs and the pinned version of every
source at each. It states no cause: a result may come and go with a new pin or with a change of
a link rule. A view of the two published reports; it adds nothing.

Needs a clone with the tags (git show reads the files at each ref); not for a shallow checkout.
No sign-in content (link-check-signin.ttl is not read).

    python examples/link_check_diff.py ct-2026-09-25_cosmos-r19.4 ct-2026-09-25_cosmos-r20
    python examples/link_check_diff.py ct-2026-09-25_cosmos-r19.4 ct-2026-09-25_cosmos-r20 --out examples/pages/link_check_diff.html"""
import argparse
import html
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from pyoxigraph import RdfFormat, Store  # noqa: E402
from rdflib import RDF, SH, Graph  # noqa: E402

CHECK = 'linked/link-check.ttl'
PINS = 'Reference_Versions.json'
ID = 'https://kerfors.github.io/cdisc-for-all/id/'
SHAPE = 'https://kerfors.github.io/cdisc-for-all/shape/'
# The shape of each kind of result is the link shape with one of these endings (cfa.link)
ENDINGS = ['-ambiguous', '-flagged', '-other-domain']

STYLE = """
body { font-family: system-ui, sans-serif; margin: 2em auto; max-width: 75em; padding: 0 1em; color: #222; }
h1 { font-size: 1.5em; } h2 { font-size: 1.15em; margin-top: 2em; border-bottom: 1px solid #ccc; }
h3 { font-size: 1em; margin: 1.5em 0 0.2em; }
table { border-collapse: collapse; width: 100%; font-size: 0.88em; margin: 0.5em 0 1em; }
th, td { border: 1px solid #ddd; padding: 0.25em 0.5em; text-align: left; vertical-align: top; }
th { background: #f3f3f3; } td.n { text-align: right; } code { font-size: 0.95em; } .muted { color: #666; }
"""


def git_show(ref, path):
    return subprocess.run(['git', '-C', str(REPO_ROOT), 'show', f'{ref}:{path}'], capture_output=True, check=True).stdout


def commit_of(ref):
    return subprocess.run(['git', '-C', str(REPO_ROOT), 'rev-parse', '--short', f'{ref}^{{commit}}'],
                          capture_output=True, check=True, text=True).stdout.strip()


def shape_name(iri):
    """The shape name as the report gives it, and the name of its link (the shape name without ENDINGS)."""
    if not iri.startswith(SHAPE):
        raise ValueError(f'{iri}: not a link shape')
    name = unquote(iri[len(SHAPE):])
    link = next((name[:-len(x)] for x in ENDINGS if name.endswith(x)), name)
    return name, link


def report(ref):
    """The results of link-check.ttl at ref: per result IRI its shape, link, row (focus node), Value
    and reason (the sh:resultMessage that is not the link-name message)."""
    g = Graph().parse(data=git_show(ref, CHECK), format='turtle')
    out = {}
    for r in g.subjects(RDF.type, SH.ValidationResult):
        shape, link = shape_name(str(g.value(r, SH.sourceShape)))
        messages = [str(m) for m in g.objects(r, SH.resultMessage) if not str(m).startswith(link + ':')]
        if len(messages) != 1:
            raise ValueError(f'{ref} {r}: expected one reason message, found {len(messages)}')
        out[str(r)] = {'shape': shape, 'link': link, 'node': str(g.value(r, SH.focusNode)),
                       'value': str(g.value(r, SH.value)), 'reason': messages[0]}
    return out


def row_store(ref, sources):
    """The base graphs of the given sources at ref in one store."""
    store = Store()
    for source in sorted(sources):
        store.bulk_load(git_show(ref, f'base/{source}/{source}.ttl'), format=RdfFormat.TURTLE)
    return store


def source_of(node):
    if not node.startswith(ID):
        raise ValueError(f'{node}: not a row IRI')
    return node[len(ID):].split('/')[0]


def has_row(store, node):
    return bool(store.query(f'ASK {{ <{node}> ?p ?o }}'))


def compare(old, new):
    """Results only in old, only in new, and in both with a difference. A result is the same when
    its IRI is the same. A result only in old and one only in new with the same link and row,
    and no other result of that link and row on either side, are one result that changed
    (for example its shape or its Value)."""
    gone = {k: old[k] for k in old.keys() - new.keys()}
    came = {k: new[k] for k in new.keys() - old.keys()}
    changed = [(old[k], new[k]) for k in sorted(old.keys() & new.keys()) if old[k] != new[k]]

    def by_row(results):
        rows = {}
        for k, r in results.items():
            rows.setdefault((r['link'], r['node']), []).append(k)
        return rows

    gone_rows, came_rows = by_row(gone), by_row(came)
    for row in sorted(gone_rows.keys() & came_rows.keys()):
        if len(gone_rows[row]) == 1 and len(came_rows[row]) == 1:
            changed.append((gone.pop(gone_rows[row][0]), came.pop(came_rows[row][0])))
    return gone, came, changed


def pins_table(old_ref, new_ref):
    e = html.escape
    old = json.loads(git_show(old_ref, PINS))
    new = json.loads(git_show(new_ref, PINS))
    parts = [f'<table><tr><th>Source</th><th>{e(old_ref)}</th><th>{e(new_ref)}</th></tr>']
    for source in sorted(old.keys() | new.keys()):
        a = old.get(source, {}).get('version', '(none)')
        b = new.get(source, {}).get('version', '(none)')
        mark = '' if a == b else ' <span class="muted">(other pin)</span>'
        parts.append(f'<tr><td>{e(source)}</td><td>{e(a)}</td><td>{e(b)}{mark}</td></tr>')
    parts.append('</table>')
    return parts


def key(node):
    return '/'.join(unquote(k) for k in node[len(ID):].split('/')[2:])


def table(results, store, other_ref):
    e = html.escape
    parts = [f'<table><tr><th>Row (key after the table)</th><th>Shape</th><th>Value</th><th>Reason</th>'
             f'<th>Row in {e(other_ref)}</th></tr>']
    for r in sorted(results, key=lambda r: (key(r['node']), r['shape'], r['value'])):
        there = 'yes' if has_row(store, r['node']) else 'no'
        parts.append(f'<tr><td>{e(key(r["node"]))}</td><td>{e(r["shape"])}</td><td>{e(r["value"])}</td>'
                     f'<td>{e(r["reason"])}</td><td>{there}</td></tr>')
    parts.append('</table>')
    return parts


def changed_table(pairs, old_ref, new_ref):
    e = html.escape
    parts = ['<table><tr><th>Row (key after the table)</th><th>Column</th>'
             f'<th>{e(old_ref)}</th><th>{e(new_ref)}</th></tr>']
    for a, b in sorted(pairs, key=lambda p: key(p[0]['node'])):
        diff = [c for c in ('shape', 'value', 'reason') if a[c] != b[c]]
        for i, c in enumerate(diff):
            row = f'<td rowspan="{len(diff)}">{e(key(a["node"]))}</td>' if i == 0 else ''
            parts.append(f'<tr>{row}<td>{c}</td><td>{e(a[c])}</td><td>{e(b[c])}</td></tr>')
    parts.append('</table>')
    return parts


def page(old_ref, new_ref, old, new):
    e = html.escape
    gone, came, changed = compare(old, new)
    new_store = row_store(new_ref, {source_of(r['node']) for r in gone.values()})
    old_store = row_store(old_ref, {source_of(r['node']) for r in came.values()})
    links = sorted({r['link'] for r in gone.values()} | {r['link'] for r in came.values()} | {a['link'] for a, b in changed})
    parts = ['<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">',
             '<title>cdisc-for-all: Link_Check from release to release</title>', f'<style>{STYLE}</style></head><body>',
             '<h1>Link_Check from release to release</h1>',
             f'<p>The results of <code>{CHECK}</code> at <code>{e(old_ref)}</code> ({commit_of(old_ref)}): {len(old)}, '
             f'and at <code>{e(new_ref)}</code> ({commit_of(new_ref)}): {len(new)}. '
             'A result is the same in both when its IRI is the same. Per link: the results only in the old report, '
             'the results only in the new report, and the results in both whose shape, Value or reason differ '
             '(a result only in the old and one only in the new with the same link and row, and no other result '
             'of that row, count as one result that changed). For a result only in one report, "Row in" says '
             'whether its row is in the base graph of the other ref. The page states no cause: a result may come '
             'or go with a new pin or with a change of a link rule (see CHANGES.md between the two refs). '
             'Links that start from or end at a sign-in source are not shown.</p>',
             '<h2>Pinned versions</h2>']
    parts.extend(pins_table(old_ref, new_ref))
    parts.append('<h2>Summary</h2><table><tr><th>Link</th><th class="n">Only in old</th>'
                 '<th class="n">Only in new</th><th class="n">Changed</th></tr>')
    for link in links:
        n_gone = sum(r['link'] == link for r in gone.values())
        n_came = sum(r['link'] == link for r in came.values())
        n_changed = sum(a['link'] == link for a, b in changed)
        parts.append(f'<tr><td><a href="#{e(link)}">{e(link)}</a></td><td class="n">{n_gone}</td>'
                     f'<td class="n">{n_came}</td><td class="n">{n_changed}</td></tr>')
    parts.append('</table>')
    for link in links:
        parts.append(f'<h2 id="{e(link)}">{e(link)}</h2>')
        items = [r for r in gone.values() if r['link'] == link]
        if items:
            parts.append(f'<h3>Only in {e(old_ref)} ({len(items)})</h3>')
            parts.extend(table(items, new_store, new_ref))
        items = [r for r in came.values() if r['link'] == link]
        if items:
            parts.append(f'<h3>Only in {e(new_ref)} ({len(items)})</h3>')
            parts.extend(table(items, old_store, old_ref))
        pairs = [(a, b) for a, b in changed if a['link'] == link]
        if pairs:
            parts.append(f'<h3>In both, changed ({len(pairs)})</h3>')
            parts.extend(changed_table(pairs, old_ref, new_ref))
    parts.append('</body></html>\n')
    return '\n'.join(parts)


def main():
    parser = argparse.ArgumentParser(description='Link_Check at two git refs, compared.')
    parser.add_argument('old', help='the older git ref, for example a release tag')
    parser.add_argument('new', help='the newer git ref, for example a release tag or main')
    parser.add_argument('--out', type=Path, default=REPO_ROOT / 'examples' / 'output' / 'link_check_diff.html')
    args = parser.parse_args()
    old, new = report(args.old), report(args.new)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page(args.old, args.new, old, new), encoding='utf-8')
    print(f'{args.old}: {len(old)} results, {args.new}: {len(new)} results -> {args.out}')


if __name__ == '__main__':
    main()
