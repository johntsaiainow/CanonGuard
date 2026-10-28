#!/usr/bin/env python3
"""V0.9.5 read-only source integrity and byte-preserving UTF-8 recovery.

No encoding guessing: undecodable bytes are represented as ASCII \\xNN escapes
in displayed evidence. Original bytes are never rewritten.
"""
import argparse
import hashlib
import json
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def display(text):
    return ''.join(f'\\x{ord(c)-0xdc00:02X}' if 0xdc80 <= ord(c) <= 0xdcff else c for c in text)


def load_source(path):
    """Return line records and integrity metadata; no writes, no codec guessing."""
    data = Path(path).read_bytes()
    digest = sha256(data)
    # Byte-oriented line separation ensures line hashes refer to original bytes.
    raw_lines = data.splitlines()
    lines = []
    invalid_lines = []
    for number, raw in enumerate(raw_lines, 1):
        if number == 1 and raw.startswith(b'\xef\xbb\xbf'):
            raw_for_decode = raw[3:]
        else:
            raw_for_decode = raw
        decoded = raw_for_decode.decode('utf-8', errors='surrogateescape')
        invalid = any(0xdc80 <= ord(c) <= 0xdcff for c in decoded)
        if invalid:
            invalid_lines.append(number)
        lines.append({'number': number, 'text': display(decoded), 'raw_sha256': sha256(raw),
                      'encoding_valid': not invalid})
    return {'source_sha256': digest, 'byte_count': len(data), 'lines': lines,
            'encoding_status': 'INVALID_UTF8_RECOVERED' if invalid_lines else 'UTF8_VALID',
            'invalid_line_numbers': invalid_lines,
            'recovery_method': 'UTF8_SURROGATEESCAPE_BYTE_ESCAPES'}


def audit(incoming):
    incoming = Path(incoming).resolve()
    if not incoming.is_dir():
        raise ValueError(f'not a directory: {incoming}')
    files = []
    for path in sorted(incoming.rglob('*.md')):
        if path.is_symlink() or not path.is_file():
            continue
        result = load_source(path)
        files.append({'source_path': path.relative_to(incoming).as_posix(),
                      'source_sha256': result['source_sha256'],
                      'byte_count': result['byte_count'],
                      'encoding_status': result['encoding_status'],
                      'invalid_line_numbers': result['invalid_line_numbers']})
    return {'version': '0.9.5', 'read_only': True, 'files_count': len(files),
            'recovered_file_count': sum(f['encoding_status'] != 'UTF8_VALID' for f in files),
            'files': files}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    p.add_argument('--invalid-only', action='store_true')
    args = p.parse_args()
    result = audit(args.incoming)
    if args.invalid_only:
        result['files'] = [f for f in result['files'] if f['encoding_status'] != 'UTF8_VALID']
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
