"""Inspect IPA metadata and permissions without executing or extracting app code."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import plistlib
import struct
from urllib.parse import quote
import zipfile

ROOT = Path(__file__).resolve().parents[1]

def macho_entitlements(binary: bytes) -> set[str]:
    if binary[:4] in (b'\xca\xfe\xba\xbe', b'\xca\xfe\xba\xbf'):
        fat64 = binary[:4] == b'\xca\xfe\xba\xbf'
        count = struct.unpack_from('>I', binary, 4)[0]
        if count > 64:
            raise ValueError('Too many Mach-O architectures')
        found = set()
        for index in range(count):
            pos = 8 + index * (32 if fat64 else 20)
            offset, length = struct.unpack_from('>QQ' if fat64 else '>II', binary, pos + 8)
            if offset + length > len(binary):
                raise ValueError('Invalid Mach-O slice')
            found |= macho_entitlements(binary[offset:offset + length])
        return found
    magic = binary[:4]
    if magic not in (b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe'):
        raise ValueError('Unsupported executable format')
    header = 32 if magic == b'\xcf\xfa\xed\xfe' else 28
    commands = struct.unpack_from('<I', binary, 16)[0]
    if commands > 4096:
        raise ValueError('Too many Mach-O load commands')
    pos, signature = header, None
    for _ in range(commands):
        command, size = struct.unpack_from('<II', binary, pos)
        if size < 8 or pos + size > len(binary):
            raise ValueError('Invalid Mach-O load command')
        if command in (0x21, 0x2C) and struct.unpack_from('<I', binary, pos + 16)[0]:
            raise ValueError('Encrypted App Store IPAs cannot be re-signed by AltStore')
        if command == 0x1D:
            offset, length = struct.unpack_from('<II', binary, pos + 8)
            if offset + length > len(binary):
                raise ValueError('Invalid code signature bounds')
            signature = binary[offset:offset + length]
        pos += size
    if not signature:
        return set()
    magic, length, count = struct.unpack_from('>III', signature)
    if magic != 0xFADE0CC0 or length > len(signature) or count > 128:
        raise ValueError('Unsupported code signature container')
    xml, der = None, False
    for index in range(count):
        slot, offset = struct.unpack_from('>II', signature, 12 + index * 8)
        if offset + 8 > length:
            raise ValueError('Invalid signature slot')
        blob_magic, blob_length = struct.unpack_from('>II', signature, offset)
        if blob_length < 8 or offset + blob_length > length:
            raise ValueError('Invalid signature blob')
        if slot == 5 and blob_magic == 0xFADE7171:
            xml = signature[offset + 8:offset + blob_length]
        if slot == 7:
            der = True
    if xml is None:
        if der:
            raise ValueError('DER-only entitlements need an explicit macOS permissions review')
        return set()
    permissions = plistlib.loads(xml)
    if not isinstance(permissions, dict):
        raise ValueError('Entitlements are not a dictionary')
    return set(permissions) - {'application-identifier', 'com.apple.developer.team-identifier'}

def inspect_ipa(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        if archive.testzip():
            raise ValueError('IPA ZIP integrity check failed')
        names = archive.namelist()
        roots = [name for name in names if name.startswith('Payload/') and name.count('/') == 2 and name.endswith('.app/Info.plist')]
        if len(roots) != 1:
            raise ValueError('Expected exactly one app in Payload')
        info = plistlib.loads(archive.read(roots[0]))
        if info.get('DTPlatformName') not in (None, 'iphoneos') or info.get('CFBundleSupportedPlatforms') == ['iPhoneSimulator']:
            raise ValueError('Simulator apps cannot be installed on iPhone')
        if info.get('CFBundlePackageType') != 'APPL':
            raise ValueError('IPA does not contain an application')
        privacy, entitlements = {}, set()
        app_root = roots[0].removesuffix('Info.plist')
        for name in names:
            if not name.startswith(app_root) or not name.endswith(('.app/Info.plist', '.appex/Info.plist')):
                continue
            bundle = plistlib.loads(archive.read(name))
            executable = bundle.get('CFBundleExecutable')
            if not executable:
                continue
            entitlements |= macho_entitlements(archive.read(name.removesuffix('Info.plist') + executable))
            for key, value in bundle.items():
                if key.startswith('NS') and key.endswith('UsageDescription'):
                    if key in privacy and privacy[key] != value:
                        raise ValueError(f'Conflicting privacy descriptions: {key}')
                    privacy[key] = value
        return {
            'name': info.get('CFBundleDisplayName', info.get('CFBundleName')),
            'bundleIdentifier': info['CFBundleIdentifier'],
            'version': info['CFBundleShortVersionString'],
            'buildVersion': str(info['CFBundleVersion']),
            'minOSVersion': info.get('MinimumOSVersion', '17.4'),
            'size': path.stat().st_size,
            'sha256': hashlib.file_digest(path.open('rb'), 'sha256').hexdigest(),
            'appPermissions': {'entitlements': sorted(entitlements), 'privacy': privacy},
        }

def update(path: Path, tag: str, date: str | None = None) -> dict:
    config = json.loads((ROOT / 'catalog.json').read_text())
    metadata = inspect_ipa(path)
    bundle = metadata['bundleIdentifier']
    if bundle not in config['apps']:
        raise ValueError(f'Add author, description and icon for {bundle} to catalog.json first')
    output = ROOT / 'docs/source.json'
    source = json.loads(output.read_text()) if output.exists() else {
        'name': config['name'], 'identifier': config['identifier'],
        'subtitle': 'A small library. One source.', 'description': config['description'],
        'website': config['sourceURL'].removesuffix('source.json'),
        'iconURL': config['apps'][bundle]['iconURL'], 'tintColor': '#3663F5',
        'apps': [], 'news': [],
    }
    source.update({'name': config['name'], 'identifier': config['identifier'],
                   'description': config['description'],
                   'iconURL': next(iter(config['apps'].values()))['iconURL']})
    record = next((app for app in source['apps'] if app['bundleIdentifier'] == bundle), None)
    if record is None:
        record = {'bundleIdentifier': bundle, 'versions': []}
        source['apps'].append(record)
    public_keys = ('name', 'developerName', 'subtitle', 'localizedDescription', 'iconURL', 'tintColor', 'category', 'screenshots')
    record.update({key: value for key, value in config['apps'][bundle].items() if key in public_keys})
    record['appPermissions'] = metadata['appPermissions']
    asset_url = f"https://github.com/{config['repository']}/releases/download/{quote(tag, safe='')}/{quote(path.name)}"
    version = {key: metadata[key] for key in ('version', 'buildVersion', 'minOSVersion', 'size')}
    version.update({'date': date or datetime.now(timezone.utc).isoformat(timespec='seconds'), 'downloadURL': asset_url})
    record['versions'] = [version] + [v for v in record['versions'] if (v['version'], v.get('buildVersion')) != (version['version'], version['buildVersion'])]
    output.write_text(json.dumps(source, indent=2, ensure_ascii=False) + '\n')
    checksums_path = ROOT / 'docs/checksums.json'
    checksums = json.loads(checksums_path.read_text()) if checksums_path.exists() else {}
    checksums[asset_url] = {'sha256': metadata['sha256'], 'size': metadata['size']}
    checksums_path.write_text(json.dumps(checksums, indent=2) + '\n')
    return metadata

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ipa', type=Path)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--date')
    args = parser.parse_args()
    print(json.dumps(update(args.ipa, args.tag, args.date), indent=2))
