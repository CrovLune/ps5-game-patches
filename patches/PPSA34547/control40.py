"""Verify/export the exact CONTROL Resonant 01.300.300 Quality-40 candidate."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent


def manifest():
    return json.loads((ROOT / 'patch-manifest.json').read_text())


def verify(image):
    data = manifest()
    if len(image) != data['imageLength']:
        raise ValueError('Expected the documented flat native main-image capture')
    for window in data['fingerprints']:
        offset, length = int(window['offset'], 16), window['length']
        if hashlib.sha256(image[offset:offset + length]).hexdigest() != window['sha256']:
            raise ValueError('Original function fingerprint mismatch at ' + window['offset'])
    for edit in data['edits']:
        offset = int(edit['offset'], 16)
        old, new = bytes.fromhex(edit['original']), bytes.fromhex(edit['replacement'])
        if not old or len(old) != len(new):
            raise ValueError('Invalid edit width')
        if image[offset:offset + len(old)] != old:
            raise ValueError('Original bytes mismatch at ' + edit['offset'])
    return {'status': 'offline original-byte/fingerprint verification',
            'titleId': data['titleId'], 'version': data['version'],
            'editCount': len(data['edits']),
            'inputSha256': hashlib.sha256(image).hexdigest()}


def xml_bytes():
    data = manifest()
    patch = ET.Element('Patch')
    ET.SubElement(ET.SubElement(patch, 'TitleID'), 'ID').text = data['titleId']
    meta = ET.SubElement(patch, 'Metadata', {
        'Title': 'CONTROL Resonant', 'Name': '40 fps Quality via native Balanced timing',
        'Note': 'Select Quality. Targets 40 fps on a 120 Hz display; falls back to 30 fps without 120 Hz. Retains the base PS5 renderer/upscaler. Ray tracing is unchanged.',
        'Author': 'Codex', 'PatchVer': '0.1', 'AppVer': data['version'],
        'ImageBase': '0x00000000', 'AppElf': 'eboot.bin'})
    lines = ET.SubElement(meta, 'PatchList')
    for edit in data['edits']:
        lines.append(ET.Comment(' Expected original: ' + edit['original'] + ' '))
        ET.SubElement(lines, 'Line', {'Type': 'bytes', 'Address': '0x' + edit['offset'],
                                     'Value': edit['replacement']})
    ET.indent(patch)
    return ET.tostring(patch, encoding='utf-8', xml_declaration=True) + b'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--xml-output', type=Path)
    args = parser.parse_args()
    report = verify(args.capture.read_bytes())
    if args.xml_output:
        with args.xml_output.open('xb') as stream:
            stream.write(xml_bytes())
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
