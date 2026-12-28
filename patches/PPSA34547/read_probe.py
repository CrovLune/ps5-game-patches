"""Run this build's read-only SDK probe through an existing loader."""
import argparse
import json
from pathlib import Path
import socket
import time
import urllib.request


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('host')
    p.add_argument('elf', type=Path)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('Output already exists')

    def state():
        with urllib.request.urlopen('http://' + args.host + ':9999/api/state', timeout=8) as response:
            value = json.load(response)
        game = value['running']
        if not (game.get('running') and game['titleId'] == 'PPSA34547'
                and game['contentVersion'] == '01.300.300' and game['imageBase'] == '0x400000'):
            raise RuntimeError('Running game/build/base mismatch')
        return {key: game[key] for key in ('titleId', 'contentVersion', 'pid', 'imageBase', 'startedAt')}

    before = state()
    start = time.monotonic()
    with socket.create_connection((args.host, 9021), timeout=10) as connection:
        connection.settimeout(45)
        connection.sendall(args.elf.read_bytes())
        connection.shutdown(socket.SHUT_WR)
        raw = bytearray()
        while True:
            chunk = connection.recv(8192)
            if not chunk:
                break
            raw.extend(chunk)
            if len(raw) > 1024 * 1024:
                raise RuntimeError('Probe response too large')
    value = json.loads(raw)
    if state() != before or not value.get('ok') or value.get('pid') != before['pid'] or not value.get('birth'):
        raise RuntimeError('Probe/session verification failed')
    report = {'session': before, 'hostElapsedSeconds': time.monotonic() - start, 'probe': value}
    if 'samples' in value:
        samples = value['samples']
        if len(samples) != 25 or not all(item['coherent'] for item in samples):
            raise RuntimeError('Incomplete/incoherent frame ring')
        elapsed = samples[-1]['seconds'] - samples[0]['seconds']
        advance = samples[-1]['latestFrameId'] - samples[0]['latestFrameId']
        if elapsed <= 0 or advance < 0:
            raise RuntimeError('Invalid frame sequence')
        report['engineFrameTagsPerSecond'] = advance / elapsed
        report['sampleSeconds'] = elapsed
        report['frameAdvance'] = advance
    with args.output.open('x') as stream:
        args.output.chmod(0o600)
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print(json.dumps({key: value for key, value in report.items() if key != 'session'}, indent=2))


if __name__ == '__main__':
    main()
