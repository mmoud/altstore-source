#!/usr/bin/env python3
"""Publish a local IPA and update this repository's AltStore source."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from catalog import ROOT, inspect_ipa, update

def run(args, **kwargs):
    return subprocess.run(args, check=True, cwd=ROOT, **kwargs)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('ipa', type=Path)
parser.add_argument('--tag', required=True, help='A new release tag, e.g. openscreens-1.3.0-5')
args = parser.parse_args()
ipa = args.ipa.resolve()
config = json.loads((ROOT / 'catalog.json').read_text())
metadata = inspect_ipa(ipa)
if metadata['bundleIdentifier'] not in config['apps']:
    raise SystemExit('Add the new app author, description, and icon to catalog.json before publishing.')
if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip():
    raise SystemExit('Commit or stash local changes before publishing.')
exists = subprocess.run(['gh','release','view',args.tag,'--repo',config['repository']],cwd=ROOT,capture_output=True)
if exists.returncode == 0:
    raise SystemExit('That release tag already exists. Use a new tag; published releases are not overwritten.')
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    checksum = work / (ipa.name + '.sha256')
    checksum.write_text(metadata['sha256'] + '  ' + ipa.name + '\n')
    notes = work / 'release.md'
    notes.write_text(f"Independent {metadata['name']} IPA, version {metadata['version']} ({metadata['buildVersion']}).\n\n"
                     f"Requires iOS {metadata['minOSVersion']} or newer. Install with AltStore Classic, which signs the IPA with your Apple Account.\n\n"
                     f"SHA-256: `{metadata['sha256']}`\n\nOriginal author and project details are in the repository catalogue and licenses.\n")
    run(['gh','release','create',args.tag,str(ipa),str(checksum),'--repo',config['repository'],
         '--title',f"{metadata['name']} {metadata['version']} ({metadata['buildVersion']})",'--notes-file',str(notes)])
update(ipa,args.tag)
run(['git','add','docs/source.json','docs/checksums.json'])
run(['git','commit','-m',f"Publish {metadata['name']} {metadata['version']} ({metadata['buildVersion']})"])
run(['git','push','origin','main'])
print('Published. The same AltStore source URL will list this release after Pages updates.')
