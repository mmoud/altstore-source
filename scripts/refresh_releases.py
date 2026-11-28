"""Refresh known apps after an IPA is uploaded through GitHub Releases."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from catalog import ROOT, inspect_ipa, update

event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
repository = json.loads((ROOT / 'catalog.json').read_text())['repository']
release = event.get('release')
if release is None:
    latest = json.loads(subprocess.check_output(['gh','release','view','--repo',repository,
        '--json','tagName,isDraft,isPrerelease,publishedAt,assets'],text=True))
    release = {'tag_name':latest['tagName'],'draft':latest['isDraft'],
        'prerelease':latest['isPrerelease'],'published_at':latest['publishedAt'],
        'assets':latest['assets']}
if release.get('draft') or release.get('prerelease'):
    raise SystemExit('Only published stable releases are added to the catalogue.')
assets = [asset['name'] for asset in release['assets'] if asset['name'].lower().endswith('.ipa')]
if not assets:
    raise SystemExit('No IPA attached; source unchanged.')
with tempfile.TemporaryDirectory() as directory:
    for name in assets:
        if Path(name).name != name:
            raise ValueError('Invalid asset filename')
        subprocess.run(['gh','release','download',release['tag_name'],'--repo',repository,
                        '--pattern',name,'--dir',directory],check=True)
        path = Path(directory) / name
        metadata = inspect_ipa(path)
        config = json.loads((ROOT / 'catalog.json').read_text())
        if metadata['bundleIdentifier'] not in config['apps']:
            raise ValueError(f"Add {metadata['bundleIdentifier']} metadata to catalog.json first")
        update(path,release['tag_name'],release['published_at'])
        print('Catalogue updated for ' + metadata['name'] + ' ' + metadata['version'])
