"""Verify an archived failed RT candidate; normal use does not export XML."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import control40

ROOT = Path(__file__).parent


def verify(image):
    report = control40.verify(image)
    rt = json.loads((ROOT / 'rt-manifest.json').read_text())
    offset = int(rt['functionOffset'], 16)
    if hashlib.sha256(image[offset:offset + rt['functionLength']]).hexdigest() != rt['functionSha256']:
        raise ValueError('RT sanitizer fingerprint mismatch')
    window = rt['deviceInitFingerprint']
    address = int(window['offset'], 16)
    if hashlib.sha256(image[address:address + window['length']]).hexdigest() != window['sha256']:
        raise ValueError('RT device-initialization fingerprint mismatch')
    for edit in rt['edits']:
        address = int(edit['offset'], 16)
        before, after = bytes.fromhex(edit['original']), bytes.fromhex(edit['replacement'])
        if len(before) != len(after) or not before or image[address:address + len(before)] != before:
            raise ValueError('RT code/padding mismatch at ' + edit['offset'])
    return {**report, 'rtEntry': rt['name'], 'rtEditCount': len(rt['edits'])}


def xml_bytes():
    rt = json.loads((ROOT / 'rt-manifest.json').read_text())
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    patch = ET.fromstring(control40.xml_bytes(), parser=parser)
    meta = ET.SubElement(patch, 'Metadata', {
        'Title': 'CONTROL Resonant', 'Name': rt['name'],
        'Note': 'KNOWN FAILED RESEARCH CANDIDATE: crashed before menu on standard PS5. Not a usable RT patch. Keep disabled. Original Quality-40 is available separately.',
        'Author': 'Codex', 'PatchVer': '0.1', 'AppVer': rt['version'],
        'ImageBase': '0x00000000', 'AppElf': 'eboot.bin'})
    lines = ET.SubElement(meta, 'PatchList')
    for edit in rt['edits']:
        lines.append(ET.Comment(' Expected original: ' + edit['original'] + ' '))
        ET.SubElement(lines, 'Line', {'Type': 'bytes', 'Address': '0x' + edit['offset'], 'Value': edit['replacement']})
    ET.indent(patch)
    return ET.tostring(patch, encoding='utf-8', xml_declaration=True) + b'\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture', type=Path)
    p.add_argument('--xml-output', type=Path)
    p.add_argument('--export-known-failed-candidate', action='store_true',
                   help='Explicitly export the archived candidate that crashed before menu; research only')
    args = p.parse_args()
    if args.xml_output and not args.export_known_failed_candidate:
        p.error('This RT candidate crashed before menu. Normal verification does not export installable XML.')
    report = verify(args.capture.read_bytes())
    report['consoleStatus'] = 'FAILED / rolled back; not a usable RT patch'
    if args.xml_output:
        with args.xml_output.open('xb') as stream:
            stream.write(xml_bytes())
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
