"""The download of a release: one .tar.gz of the published graphs, built from a clean clone.

What goes in: every distribution that catalog.ttl lists, except the Excel views (the RDF dumps of
the base graphs, the link graphs, the COSMoS model graph, Link_Check, the vocabulary, and the
SSSOM file), plus catalog.ttl itself (the SHA-256 of every other file) and LICENSE. Each file must
be tracked by git and, where catalog.ttl lists it, have the SHA-256 catalog.ttl gives; anything
else stops the build. The sign-in graphs and the -signin files are not tracked by git, so they
cannot be in it.

The archive is reproducible: files in name order under one folder named as the archive, a fixed
time (1980-01-01, as for the Excel views; not a date of the content), no owner, mode 644, gzip
level 9 without file name and time. Rebuilt from the same commit with the same zlib, it has the
same SHA-256.

Writes to the output folder: cdisc-for-all_<tag>.tar.gz, SHA256SUMS (the archive's SHA-256) and
NOTES.md (the release notes: the pin set from catalog.ttl and the SHA-256). Run by
.github/workflows/ci.yml when a tag is pushed; from the repository root:

    python checks/make_download.py <tag> <output folder>
"""

import gzip
import hashlib
import io
import subprocess
import sys
import tarfile
from pathlib import Path

from rdflib import Graph

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from cfa import NS
from cfa.catalog import NOT_A_PRODUCT

FIXED_TIME = 315532800  # 1980-01-01T00:00:00Z
EXTRA = ['catalog.ttl', 'LICENSE']
CATALOG_QUERY = '''
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX spdx: <http://spdx.org/rdf/terms#>
SELECT ?url ?sha256 WHERE {
    ?d a dcat:Distribution ;
       dcat:downloadURL ?url ;
       spdx:checksum/spdx:checksumValue ?sha256 .
} ORDER BY ?url'''
VERSION_QUERY = '''
PREFIX dcat: <http://www.w3.org/ns/dcat#>
SELECT ?version WHERE { ?c a dcat:Catalog ; dcat:version ?version . }'''


def tracked(rel):
    result = subprocess.run(['git', 'ls-files', '--error-unmatch', rel], cwd=REPO_ROOT,
                            capture_output=True, text=True)
    return result.returncode == 0


def members(catalog):
    """The files of the archive: (path relative to the repository root, bytes), in name order."""
    files = {}
    for url, sha in catalog.query(CATALOG_QUERY):
        if not str(url).startswith(NS):
            raise ValueError(f'catalog.ttl: {url} is not under {NS}')
        rel = str(url)[len(NS):].replace('%20', ' ')
        if rel.endswith('.xlsx'):
            continue
        data = (REPO_ROOT / rel).read_bytes()
        if hashlib.sha256(data).hexdigest() != str(sha):
            raise ValueError(f'{rel}: SHA-256 is not the one catalog.ttl gives')
        files[rel] = data
    for rel in EXTRA:
        files[rel] = (REPO_ROOT / rel).read_bytes()
    untracked = [rel for rel in files if not tracked(rel)]
    if untracked:
        raise ValueError(f'not tracked by git: {", ".join(untracked)}')
    return sorted(files.items())


def tar_bytes(folder, files):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w', format=tarfile.PAX_FORMAT) as tar:
        for rel, data in files:
            info = tarfile.TarInfo(f'{folder}/{rel}')
            info.size = len(data)
            info.mtime = FIXED_TIME
            info.mode = 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ''
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def gzip_bytes(data):
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buffer, compresslevel=9, mtime=0) as gz:
        gz.write(data)
    return buffer.getvalue()


def main():
    if len(sys.argv) != 3:
        sys.exit('usage: python checks/make_download.py <tag> <output folder>')
    tag, out = sys.argv[1], Path(sys.argv[2])
    catalog = Graph().parse(REPO_ROOT / 'catalog.ttl')
    (version,), = catalog.query(VERSION_QUERY)
    name = f'cdisc-for-all_{tag}'
    files = members(catalog)
    archive = gzip_bytes(tar_bytes(name, files))
    sha = hashlib.sha256(archive).hexdigest()
    out.mkdir(parents=True, exist_ok=False)
    (out / f'{name}.tar.gz').write_bytes(archive)
    (out / 'SHA256SUMS').write_text(f'{sha}  {name}.tar.gz\n', encoding='utf-8')
    (out / 'NOTES.md').write_text(
        f'Pin set: {version}\n\n'
        f'{NOT_A_PRODUCT}\n\n'
        f'`{name}.tar.gz`: the published graphs of this tag, with `catalog.ttl` (the SHA-256 of each file) '
        f'and `LICENSE`; no Excel views, no sign-in content.\n\n'
        f'SHA-256: `{sha}`\n', encoding='utf-8')
    print(f'{name}.tar.gz: {len(files)} files, {len(archive)} bytes, SHA-256 {sha}')


if __name__ == '__main__':
    main()
