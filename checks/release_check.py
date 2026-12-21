"""Release check: each pin in Reference_Versions.json against what its publisher publishes now.

Report only: it changes no pin and no file. A pin is moved only by a decision, then by
rebuilding the reader of that source.

Per source:
- cosmos: the commit of the main branch of cdisc-org/COSMoS (git ls-remote) against the pinned
  commit; where they differ, the SHA-256 of each pinned file on main.
- sdtm-ct, nci-code-cui-map: the file at the pinned URL (EVS publishes it without a version in
  the name), its SHA-256 against the pin, and its Last-Modified date.
- ncit-flat: the release named on the first line of the EVS ReadMe.txt of NCI_Thesaurus/ against
  the pinned version.
- nsv-registry: the registry files linked on the CDISC NSV Registry page against the pinned URL,
  and the SHA-256 of the file at the pinned URL.
- sdtmig, sdtmig-fragments, sdtm-model: cdisc.org sign-in; check by hand on the page given.

Per pinned document (a source's 'documents', read for the publisher descriptions): the SHA-256 of
the document as the publisher publishes it now against the pin, and its Last-Modified date. That
is the pinned URL, except for the NCIt ReadMe.txt, pinned at its release archive URL, which does
not change: there it is the current EVS ReadMe.txt of NCI_Thesaurus/.

A source in Reference_Versions.json without a check here stops the run.

Run from the repository root, on a machine that reaches evs.nci.nih.gov and www.cdisc.org:

    python checks/release_check.py
"""

import hashlib
import json
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PINS = json.loads((REPO_ROOT / 'Reference_Versions.json').read_text(encoding='utf-8'))

USER_AGENT = 'cdisc-for-all release check'
NCIT_README = 'https://evs.nci.nih.gov/ftp1/NCI_Thesaurus/ReadMe.txt'
NSV_PAGE = 'https://www.cdisc.org/standards/terminology/non-standard-variables'
NSV_FILE = re.compile(r'href="([^"]*Approved-Non-Standard-Variable-Registry[^"]*\.xlsx)"')
COSMOS_RAW = 'https://raw.githubusercontent.com/cdisc-org/COSMoS/{commit}/{path}'
DOCUMENT_NOW = {
    ('ncit-flat', 'ReadMe.txt'): NCIT_README,
}
SIGN_IN_PAGES = {
    'sdtmig': 'https://www.cdisc.org/standards/foundational/sdtmig',
    'sdtmig-fragments': 'https://www.cdisc.org/standards/foundational/sdtmig',
    'sdtm-model': 'https://www.cdisc.org/standards/foundational/sdtm',
}


def fetch(url):
    """The body and the Last-Modified header of a GET."""
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(request) as response:
        return response.read(), response.headers.get('Last-Modified')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def check_cosmos(pin):
    out = subprocess.run(['git', 'ls-remote', pin['repository'], 'refs/heads/main'],
                         capture_output=True, text=True, check=True).stdout.split()
    main = out[0]
    if main == pin['commit']:
        return 'current', f"main is the pinned commit {pin['commit'][:7]} ({pin['version']})"
    changed = [path for path, f in pin['files'].items()
               if sha256(fetch(COSMOS_RAW.format(commit=main, path=urllib.parse.quote(path)))[0]) != f['sha256']]
    if changed:
        return 'newer release', f"main is {main[:7]}, pin {pin['commit'][:7]}; changed on main: {', '.join(changed)}"
    return 'current', f"main is {main[:7]}, pin {pin['commit'][:7]}; every pinned file is the same on main"


def check_url_file(pin):
    (name, f), = pin['files'].items()
    data, last_modified = fetch(pin['url'])
    if sha256(data) == f['sha256']:
        return 'current', f"{name}: SHA-256 equal to the pin (Last-Modified {last_modified})"
    return 'newer release', f"{name}: SHA-256 differs from the pin (Last-Modified {last_modified})"


def check_ncit_flat(pin):
    data, _ = fetch(NCIT_README)
    published = data.decode('utf-8').splitlines()[0].strip()
    if published == pin['version']:
        return 'current', f"EVS ReadMe names {published}"
    return 'newer release', f"EVS ReadMe names {published}, pin {pin['version']}"


def check_nsv_registry(pin):
    page, _ = fetch(NSV_PAGE)
    listed = sorted({urllib.parse.urljoin(NSV_PAGE, href) for href in NSV_FILE.findall(page.decode('utf-8'))})
    (name, f), = pin['files'].items()
    data, last_modified = fetch(pin['url'])
    same_file = 'SHA-256 equal to the pin' if sha256(data) == f['sha256'] else 'SHA-256 differs from the pin'
    if listed == [pin['url']]:
        return ('current' if sha256(data) == f['sha256'] else 'newer release',
                f"the NSV Registry page links the pinned file; {name}: {same_file} (Last-Modified {last_modified})")
    return 'newer release', f"the NSV Registry page links {', '.join(listed) or 'no registry file'}; pinned file: {same_file}"


def check_by_hand(source):
    def check(pin):
        return 'check by hand', f"cdisc.org sign-in; pinned {pin['title']}, version {pin['version']}; see {SIGN_IN_PAGES[source]}"
    return check


def check_document(source, name, entry):
    url = DOCUMENT_NOW.get((source, name), entry['url'])
    data, last_modified = fetch(url)
    if sha256(data) == entry['sha256']:
        return 'current', f"document {name} at {url}: SHA-256 equal to the pin (Last-Modified {last_modified})"
    return 'newer release', f"document {name} at {url}: SHA-256 differs from the pin (Last-Modified {last_modified})"


CHECKS = {
    'cosmos': check_cosmos,
    'sdtm-ct': check_url_file,
    'ncit-flat': check_ncit_flat,
    'nci-code-cui-map': check_url_file,
    'nsv-registry': check_nsv_registry,
    'sdtmig': check_by_hand('sdtmig'),
    'sdtmig-fragments': check_by_hand('sdtmig-fragments'),
    'sdtm-model': check_by_hand('sdtm-model'),
}


def main():
    unknown = set(PINS) - set(CHECKS)
    if unknown:
        raise ValueError(f'no release check for: {", ".join(sorted(unknown))}')
    for source, pin in PINS.items():
        result, detail = CHECKS[source](pin)
        print(f'{source:18} {result:14} {detail}')
        for name, entry in pin.get('documents', {}).items():
            result, detail = check_document(source, name, entry)
            print(f'{source:18} {result:14} {detail}')


if __name__ == '__main__':
    main()
