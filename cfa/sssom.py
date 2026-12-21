"""SSSOM mapping sets for the links by rule whose rule matches a general name (rule functions
in cfa.link). One row per link triple, all with one neutral predicate (matched by stated rule:
nothing more is claimed, not sameness, not broader or narrower); the comment says which part of
the rule matched. The rule itself is stated in schema/links.yaml; this module only reports it."""
import csv

import yaml

CFA_LINKS = 'https://kerfors.github.io/cdisc-for-all/def/links#'
PREDICATE_ID = 'cfa_links:matchedByStatedRule'
PREDICATE_LABEL = 'matched by stated rule'
SEMAPV = 'https://w3id.org/semapv/vocab/'
COLUMNS = ['subject_id', 'predicate_id', 'predicate_label', 'object_id', 'mapping_justification', 'comment']
# the rule functions of the links written as SSSOM (the general-name rules)
RULE_FUNCTIONS = ('sdtmig-model-variable', 'cosmos-model-variable', 'cosmos-nsv')


def branch(rule_function, vals, key):
    """The comment for one link triple: the part of the rule that matched, from the row's column
    values and the target key that matched."""
    if rule_function in ('sdtmig-model-variable', 'cosmos-model-variable'):
        variable = vals[-1]
        cls, dataset, name = key
        if dataset:
            return f'Model row with the same Class ({cls}), Dataset Name ({dataset}) and Variable Name ({name})'
        if name == variable:
            return f'Variable Name {name} (it does not start with the Dataset Name) among the variables the Model publishes for Class {cls}'
        return f'general name {name} (for {variable}) among the variables the Model publishes for Class {cls}'
    if rule_function == 'cosmos-nsv':
        domain, variable = vals
        if key[0] == variable:
            return f'sdtm_variable {variable} (it does not start with the domain {domain}) equals the registry Variable Name {key[0]}'
        return f'sdtm_variable {variable} with the domain prefix {domain} removed equals the registry Variable Name {key[0]}'
    raise ValueError(f'no SSSOM branch for rule function {rule_function!r}')


def curie(iri, prefixes):
    """The CURIE of iri under the longest matching prefix. Stops if none matches."""
    best = max((p for p, ns in prefixes.items() if iri.startswith(ns)), key=lambda p: len(prefixes[p]), default=None)
    if best is None:
        raise ValueError(f'no prefix for {iri}')
    return f'{best}:{iri[len(prefixes[best]):]}'


def expand(c, prefixes):
    p, local = c.split(':', 1)
    return prefixes[p] + local


def mapping_rows(specs_matched, prefixes):
    """specs_matched: list of (spec, matched) with matched from make_links. The rows, sorted."""
    rows = []
    for spec, matched in specs_matched:
        for (s, t), (vals, key) in matched.items():
            comment = branch(spec['rule_function'], vals, key)
            rows.append({'subject_id': curie(str(s), prefixes), 'predicate_id': PREDICATE_ID,
                         'predicate_label': PREDICATE_LABEL,
                         'object_id': curie(str(t), prefixes), 'mapping_justification': 'semapv:LexicalMatching',
                         'comment': f"{spec['name']}: {comment}"})
    return sorted(rows, key=lambda r: (r['subject_id'], r['object_id']))


def write_sssom(path, rows, metadata):
    """SSSOM TSV: the metadata as YAML in lines starting with "#", then the table."""
    header = yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True, width=10000)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        for line in header.rstrip('\n').split('\n'):
            f.write('#' + line + '\n')
        w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        w.writerows(rows)


def read_sssom(path):
    """The metadata and the rows of an SSSOM TSV written by write_sssom."""
    with open(path, encoding='utf-8', newline='') as f:
        lines = f.read().split('\n')
    meta = yaml.safe_load('\n'.join(l[1:] for l in lines if l.startswith('#')))
    body = [l for l in lines if l and not l.startswith('#')]
    return meta, list(csv.DictReader(body, delimiter='\t'))
