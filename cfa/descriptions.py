"""The publisher descriptions in the base modules: where each text comes from, and the check.

The texts are hand-kept in the LinkML modules (description, source, see_also under a class or a
column) and copied verbatim. This module re-reads the expected texts from the pinned documents
and compares them with what the modules keep, both ways:

- COSMoS (cdisc_biomedical_concepts_latest, cdisc_sdtm_dataset_specializations_latest): the slot
  description of COSMoS's own LinkML model, through the column-to-slot mapping of
  schema/cosmos_model.yaml (SchemaView.induced_slot(slot, class), so a class-specific text is used);
  source = the model file at the pinned commit; see_also = the slot IRI as COSMoS's LinkML expands
  it (the IRI cosmos-model.ttl uses). The hierarchy table has no slot in the model: not described.
- NCIt FLAT and the code-CUI map: sentences of the EVS ReadMe of the pinned release. The ReadMe
  wraps its lines, so it is read with every white-space run as one space. A sentence is found by
  the words it starts with (READ_ME_SENTENCES) and runs to the first "." followed by a space or
  the end; the sentences of one class or column are joined by one space. Which sentences: those
  that name the field (the ReadMe writes "display_name" for the column display name); the
  sentence on multiple entries names no field and goes with the class. Columns without such a
  sentence (code, concept IRI; in the CUI map code and fields 3 to 5) are not described.
- NSV Registry: the sheet "READ ME" of the pinned registry file. SDTM CT: the sheet "ReadMe" of
  the EVS SDTM Terminology.xls of the pinned release (the .txt that the reader reads has none).
  The first cell describes the class; the rows under "Column | Description" describe the
  columns, the column named as the header once the suffix " (Column A)" etc. (and a space after
  it) is stripped. A header without a row of the same name is not described (NSV READ ME
  "Requestor Remarks" is not joined to the header "Requester Remarks"). Cell text exactly as
  published.
- The sign-in sources: not described.
"""

import re

import openpyxl
import yaml
from linkml_runtime.utils.schemaview import SchemaView

from cfa import SCHEMA_DIR
from cfa.model import load_model_map
from cfa.pins import checked_document, checked_source_file, reference_versions
from cfa.rule import columns, load_module, module_source

READ_ME_SENTENCES = {
    ('ncit-flat', 'Thesaurus', None): ['The Thesaurus.txt flat file is', 'Included in this format',
                                       'If a field contains multiple entries'],
    ('ncit-flat', 'Thesaurus', 'parents'): ['The "parents" field contains', 'For root concepts without "parents"'],
    ('ncit-flat', 'Thesaurus', 'synonyms'): ['The first entry in the "synonyms" field'],
    ('ncit-flat', 'Thesaurus', 'definition'): ['The "definition" field contains'],
    ('ncit-flat', 'Thesaurus', 'display name'): ['A "display_name", "concept status" or "concept in subset"'],
    ('ncit-flat', 'Thesaurus', 'concept status'): ['A "display_name", "concept status" or "concept in subset"'],
    ('ncit-flat', 'Thesaurus', 'concept in subset'): ['A "display_name", "concept status" or "concept in subset"'],
    ('ncit-flat', 'Thesaurus', 'semantic type'): ['The "semantic type" field'],
    ('nci-code-cui-map', 'nci_code_cui_map', 'CUI'): ['The CUIs are either derived'],
}
COLUMN_SUFFIX = re.compile(r' \(Column [A-Z]\) ?$')


def _sentence(text, start):
    """The sentence of text that starts with start (exactly one), up to the first '.' followed by
    a space or the end."""
    found = [m.start() for m in re.finditer(re.escape(start), text)]
    if len(found) != 1:
        raise ValueError(f'{start!r}: found {len(found)} times in the ReadMe')
    m = re.compile(r'\.(?= |$)').search(text, found[0])
    if m is None:
        raise ValueError(f'{start!r}: no end of sentence')
    return text[found[0]:m.end()]


def expected_read_me(read_me_text, source_url):
    text = ' '.join(read_me_text.split())
    return {key: (' '.join(_sentence(text, s) for s in starts), source_url, ())
            for key, starts in READ_ME_SENTENCES.items()}


def _sheet_rows(path, sheet):
    """The rows of a sheet as tuples of cell values (xlsx with openpyxl, xls with xlrd)."""
    if str(path).endswith('.xls'):
        import xlrd
        ws = xlrd.open_workbook(str(path), on_demand=True).sheet_by_name(sheet)
        return [tuple(v if v != '' else None for v in ws.row_values(i)) for i in range(ws.nrows)]
    wb = openpyxl.load_workbook(path, read_only=True)
    rows = [r for r in wb[sheet].iter_rows(values_only=True)]
    wb.close()
    return rows


def expected_read_me_sheet(path, sheet, source_url, source, table, headers):
    """A publisher's read-me sheet: the first cell describes the class (the table); the rows under
    "Column | Description" describe the columns, named as the header once the suffix " (Column A)"
    etc. is stripped. headers: the published column names of the table (the module's attributes).
    A row whose name is not a header is not used."""
    rows = _sheet_rows(path, sheet)
    out = {(source, table, None): (rows[0][0], source_url, ())}
    start = [i for i, r in enumerate(rows) if r[:2] == ('Column', 'Description')]
    if len(start) != 1:
        raise ValueError(f'{sheet}: no single row "Column | Description"')
    for r in rows[start[0] + 1:]:
        if r[0] is None or r[1] is None:
            break
        name = COLUMN_SUFFIX.sub('', r[0])
        if name in headers:
            out[(source, table, name)] = (r[1], source_url, ())
    return out


def expected_cosmos(map_path, model_paths, base_sv, source_urls):
    """model_paths: {model key: path of the pinned model file}; source_urls: {model key: URL of the
    model file at the pinned commit}."""
    mm = load_model_map(map_path, model_paths, base_sv)
    views = {k: SchemaView(str(p)) for k, p in model_paths.items()}
    out = {}
    for name, c in mm['classes'].items():
        for slot, spec in c['slots'].items():
            if 'column' not in spec:
                continue
            key = ('cosmos', c['table'], spec['column'])
            if key in out:
                raise ValueError(f'{key}: mapped to two slots')
            text = views[c['model']].induced_slot(slot, name).description
            if not text:
                raise ValueError(f'{name}.{slot}: no description in the model')
            out[key] = (text, source_urls[c['model']], (str(spec['iri']),))
    return out


def expected():
    """Every expected description, from the pinned documents in base/<source>/downloads/ (each
    checked against its pin)."""
    pins = reference_versions()
    out = {}
    cosmos = pins['cosmos']
    model_files = yaml.safe_load((SCHEMA_DIR / 'cosmos_model.yaml').read_text(encoding='utf-8'))['model_files']
    out.update(expected_cosmos(
        SCHEMA_DIR / 'cosmos_model.yaml',
        {k: checked_source_file('cosmos', name) for k, name in model_files.items()},
        load_module(SCHEMA_DIR / 'cosmos.yaml'),
        {k: f"{cosmos['repository']}/blob/{cosmos['commit']}/{name}" for k, name in model_files.items()}))
    out.update(expected_read_me(checked_document('ncit-flat', 'ReadMe.txt').read_text(encoding='utf-8'),
                                pins['ncit-flat']['documents']['ReadMe.txt']['url']))
    sv = load_module(SCHEMA_DIR / 'nsv_registry.yaml')
    table, = sv.all_classes()
    name, = pins['nsv-registry']['files']
    out.update(expected_read_me_sheet(checked_source_file('nsv-registry', name), 'READ ME',
                                      pins['nsv-registry']['url'], 'nsv-registry', table, columns(sv, table)))
    sv = load_module(SCHEMA_DIR / 'sdtm_ct.yaml')
    table, = sv.all_classes()
    out.update(expected_read_me_sheet(checked_document('sdtm-ct', 'SDTM Terminology.xls'), 'ReadMe',
                                      pins['sdtm-ct']['documents']['SDTM Terminology.xls']['url'], 'sdtm-ct',
                                      table, columns(sv, table)))
    return out


def kept(module_paths):
    """What the modules keep: {(source, class, column or None): (description, source, see_also)}."""
    out = {}
    for path in module_paths:
        sv = load_module(path)
        src = module_source(sv)
        for table in sv.all_classes():
            cls = sv.get_class(table)
            items = [(None, cls)] + list((cls.attributes or {}).items())
            for col, el in items:
                if el.description or el.source or el.see_also:
                    out[(src, table, col)] = (el.description, el.source, tuple(el.see_also or ()))
    return out


def compare(expected, kept_texts):
    """Differences, as rows {key, what}: expected but not kept, kept but not expected, text,
    source or see_also different. Empty: equal."""
    diffs = []
    for key in sorted(set(expected) | set(kept_texts), key=str):
        if key not in kept_texts:
            diffs.append({'key': key, 'what': 'expected, not kept'})
        elif key not in expected:
            diffs.append({'key': key, 'what': 'kept, not expected'})
        else:
            for i, what in enumerate(('text', 'source', 'see_also')):
                if expected[key][i] != kept_texts[key][i]:
                    diffs.append({'key': key, 'what': f'{what} differs'})
    return diffs
