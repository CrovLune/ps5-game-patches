"""Copy the stock Sony text config, changing only its title-patch directory."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re


def make_config(stock, profile_path):
    path = PurePosixPath(profile_path)
    if (not re.fullmatch(r'/data/cvx-graphics/[A-Za-z0-9_./-]+', profile_path)
            or '..' in path.parts or str(path) != profile_path):
        raise ValueError('Expected a normalized profile directory under /data/cvx-graphics/')
    old = b'--path-patches="/app0/patches"'
    if stock.count(old) != 1 or stock.count(b'--ps2-title-id=SLES-50306') != 1:
        raise ValueError('Expected the stock SLES-50306 config and exactly one patch-directory setting')
    return stock.replace(old, b'--path-patches="' + profile_path.encode('ascii') + b'"')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock_config', type=Path)
    parser.add_argument('--profile-path', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    stock = args.stock_config.read_bytes()
    config = make_config(stock, args.profile_path)
    with args.output.open('xb') as stream:
        stream.write(config)
    print(json.dumps({'profile': args.profile_path,
                      'originalSha256': hashlib.sha256(stock).hexdigest(),
                      'outputSha256': hashlib.sha256(config).hexdigest(),
                      'change': 'only --path-patches; original line endings and all other settings retained'}))


if __name__ == '__main__':
    main()
