#!/usr/bin/env python3
"""Export public citation metadata without modifying the private source files."""
import argparse
from pathlib import Path
import re
import tomllib
import bibtexparser

FIELDS = set('ENTRYTYPE ID abstract archiveprefix author booktitle chapter date day doi editor eid eprint isbn issn issue journal language month note number numpages pages publisher school title url volume year'.split())

def public_entry(entry, state):
    return state.get('publication_status') == 'published' or bool(entry.get('eprint')) or bool(entry.get('doi'))

def export(source, state_path, output):
    source_db = bibtexparser.loads(source.read_text())
    states = tomllib.loads(state_path.read_text())['papers']
    assert len({e['ID'] for e in source_db.entries}) == len(source_db.entries), 'Duplicate citation keys'
    out = bibtexparser.bibdatabase.BibDatabase()
    excluded = []
    for entry in source_db.entries:
        if not public_entry(entry, states[entry['ID']]):
            excluded.append(entry['ID']); continue
        clean = {k:v for k,v in entry.items() if k in FIELDS}
        # Public DOI/arXiv links remain unchanged; local file aliases never leave the source.
        for value in clean.values():
            if re.search(r'/Users/|file://|(?i:password|access_token)\s*[=:]', value):
                raise ValueError('Private metadata in public fields of '+entry['ID'])
        out.entries.append(clean)
    writer = bibtexparser.bwriter.BibTexWriter();writer.indent = '  '
    content = bibtexparser.dumps(out,writer)
    parsed = bibtexparser.loads(content)
    assert {e['ID']:e for e in parsed.entries} == {e['ID']:e for e in out.entries}
    output.write_text(content)
    return len(out.entries), excluded

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--state',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'PaperPipeline.bib')
    a=p.parse_args();count,excluded=export(a.source,a.state,a.output)
    print(f'Exported {count} public citations; omitted {len(excluded)} nonpublic entries.')
