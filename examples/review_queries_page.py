"""The review queries page: one HTML page from the review queries (examples/review_*.rq) and
their results as run (examples/cookbook/results/<query>.csv, checked by examples/cookbook/run.py).
Per query: its comment as written, the query text, and its result table. A view of the queries
and their published results for reading in a browser; it adds nothing.

    python examples/review_queries_page.py
    python examples/review_queries_page.py --out examples/pages/review_queries.html"""
import argparse
import csv
import html
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
QUERIES = REPO_ROOT / 'examples'
RESULTS = REPO_ROOT / 'examples' / 'cookbook' / 'results'
GITHUB = 'https://github.com/kerfors/cdisc-for-all/blob/main/'
# Result tables shown in groups: the column whose first value (before the separator) names the group
GROUP_BY = {}

STYLE = """
body { font-family: system-ui, sans-serif; margin: 2em auto; max-width: 75em; padding: 0 1em; color: #222; }
h1 { font-size: 1.5em; } h2 { font-size: 1.15em; margin-top: 2em; border-bottom: 1px solid #ccc; }
table { border-collapse: collapse; width: 100%; font-size: 0.88em; margin: 0.5em 0 1em; }
th, td { border: 1px solid #ddd; padding: 0.25em 0.5em; text-align: left; vertical-align: top; }
th { background: #f3f3f3; } td.n { text-align: right; }
p.comment { font-size: 0.92em; color: #333; white-space: pre-line; margin: 0.4em 0; }
pre { background: #f7f7f7; padding: 0.6em; font-size: 0.82em; overflow-x: auto; }
summary { cursor: pointer; margin: 0.3em 0; } .muted { color: #666; }
"""


def comment(rq):
    """The leading comment of a query: its paragraphs (separated by an empty '#' line) as written."""
    paragraphs, current = [], []
    for line in rq.read_text(encoding='utf-8').splitlines():
        if not line.startswith('#'):
            break
        text = line[1:].strip()
        if text:
            current.append(text)
        elif current:
            paragraphs.append(' '.join(current))
            current = []
    if current:
        paragraphs.append(' '.join(current))
    if not paragraphs or not paragraphs[0].startswith('Review query: '):
        raise ValueError(f'{rq.name}: the comment does not start with "Review query: "')
    return paragraphs[0][len('Review query: '):], paragraphs[1:]


def table(header, rows):
    e = html.escape
    parts = ['<table><tr>' + ''.join(f'<th>{e(h)}</th>' for h in header) + '</tr>']
    for row in rows:
        parts.append('<tr>' + ''.join(f'<td>{e(c)}</td>' for c in row) + '</tr>')
    parts.append('</table>')
    return parts


def page(queries):
    e = html.escape
    parts = ['<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">',
             '<title>cdisc-for-all: review queries</title>', f'<style>{STYLE}</style></head><body>',
             '<h1>Review queries</h1>',
             '<h2>What this is</h2>',
             '<p>CDISC publishes the Biomedical Concepts and SDTM Dataset Specializations (COSMoS) as tables, and SDTM '
             'Controlled Terminology and NCIt as tables too. cdisc-for-all reads each table as published into an RDF graph: '
             'one node per row, one property per column, the cell text unchanged. The graphs are linked where the published '
             'content gives a key, for example a Dataset Specialization row to its SDTM CT term, a Biomedical Concept to its '
             'NCIt concept, a Dataset Specialization to its Biomedical Concept. All of it can then be asked as one graph, '
             'with SPARQL, the W3C query language for RDF.</p>',
             '<p>A review query is such a question. Each query on this page tests one rule as CDISC wrote it in '
             '"BC Curation Principles and Completion GLs.xlsx" (COSMoS <code>bc_starter_package/doc/</code>), pinned in '
             '<code>Reference_Versions.json</code> like the content it is tested on. The comment of each query quotes the '
             'guideline cell it tests. A result row names the row of the export that does not meet the rule as written; it is '
             'a place to look, not a finding of this repository.</p>',
             '<h2>What the links add</h2>',
             '<p>Most of these queries read one table, and a filter in a spreadsheet could find the same rows. Here they are '
             'asked in one language, of one pinned set of sources, and each result names the package, the rule cell and the '
             'row. One query crosses standards: "assigned value without term" checks a Dataset Specialization row against the '
             'SDTM CT codelist it names. The checks across standards as a whole are on the '
             '<a href="link_check.html">Link_Check page</a>: every place where a published key does not resolve, for example '
             'an assigned term that is not in its codelist in the pinned SDTM CT, or a Biomedical Concept NCIt code that is '
             'not in the pinned NCIt.</p>',
             '<p>The results are for the current pins (as checked by <code>examples/cookbook/run.py</code>). Each query runs '
             'over the union of the published base graphs, the link graphs and the COSMoS model graph; no sign-in content is '
             'used.</p>',
             '<h2>The queries</h2>',
             '<table><tr><th>Query</th><th>Question</th><th class="n">Rows</th></tr>']
    for name, title, paragraphs, header, rows, query in queries:
        parts.append(f'<tr><td><a href="#{e(name)}">{e(name)}</a></td><td>{e(title)}</td>'
                     f'<td class="n">{len(rows)}</td></tr>')
    parts.append('</table>')
    for name, title, paragraphs, header, rows, query in queries:
        parts.append(f'<h2 id="{e(name)}">{e(name)} <span class="muted">({len(rows)} rows)</span></h2>')
        parts.append(f'<p><b>{e(title)}</b></p>')
        parts += [f'<p class="comment">{e(p)}</p>' for p in paragraphs]
        parts.append(f'<p class="muted"><a href="{GITHUB}examples/{e(name)}.rq">{e(name)}.rq</a> · '
                     f'<a href="{GITHUB}examples/cookbook/results/{e(name)}.csv">{e(name)}.csv</a></p>')
        parts.append(f'<details><summary>Query</summary><pre>{e(query)}</pre></details>')
        if name in GROUP_BY:
            column, sep = GROUP_BY[name]
            i = header.index(column)
            groups = {}
            for row in rows:
                groups.setdefault(row[i].split(sep)[0].strip(), []).append(row)
            parts.append(f'<p>Grouped by the first value of {e(column)}: {len(groups)} groups.</p>')
            for group, grows in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
                parts.append(f'<details><summary>{e(group) or "(empty)"} ({len(grows)})</summary>')
                parts += table(header, grows)
                parts.append('</details>')
        else:
            parts += table(header, rows)
    parts.append('</body></html>\n')
    return '\n'.join(parts)


def main():
    parser = argparse.ArgumentParser(description='The review queries page from the queries and their results.')
    parser.add_argument('--out', type=Path, default=REPO_ROOT / 'examples' / 'output' / 'review_queries.html')
    args = parser.parse_args()
    queries = []
    for rq in sorted(QUERIES.glob('review_*.rq')):
        title, paragraphs = comment(rq)
        with open(RESULTS / f'{rq.stem}.csv', newline='', encoding='utf-8') as f:
            header, *rows = list(csv.reader(f))
        queries.append((rq.stem, title, paragraphs, header, rows, rq.read_text(encoding='utf-8')))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page(queries), encoding='utf-8')
    print(f'{len(queries)} review queries -> {args.out}')


if __name__ == '__main__':
    main()
