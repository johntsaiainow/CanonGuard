"""CanonGuard v1.2 alpha1: conservative read-only Markdown scene index.

No semantic claims. Headings are candidate boundaries only. Invalid UTF-8 is
isolated per file, without repairing or modifying source material.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

SCENE_HEADING = re.compile(r'^#{1,6}\s+(.+?)\s*$', re.UNICODE)
LINE_END = re.compile(rb'\r\n|\r|\n')


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _within(path, root):
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _raw_lines(data):
    """Split only at CRLF, CR, LF; preserve each byte exactly."""
    if not data:
        return []
    result = []
    start = 0
    for match in LINE_END.finditer(data):
        result.append(data[start:match.end()])
        start = match.end()
    if start < len(data):
        result.append(data[start:])
    return result


def index_file(root, path):
    root = Path(root).resolve(strict=True)
    path = Path(path)
    if path.is_symlink() or not path.is_file() or not _within(path.resolve(), root):
        raise ValueError('unsafe or missing source')
    data = path.read_bytes()
    lines = _raw_lines(data)
    source = {'source_path': path.relative_to(root).as_posix(),
              'source_sha256': _sha(data), 'line_count': len(lines), 'segments': []}
    try:
        # Decode as one byte stream: BOM is accepted only at the beginning.
        decoded = data.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        source['status'] = 'UNSUPPORTED_ENCODING'
        source['decode_error'] = {
            'encoding': 'utf-8-sig',
            'byte_offset': exc.start,
            'byte_end': exc.end,
            'reason': exc.reason,
        }
        return source

    # str.splitlines() treats extra Unicode characters as line breaks;
    # decode raw lines instead to keep Markdown line numbers aligned.
    decoded_lines = [raw.decode('utf-8-sig' if i == 0 else 'utf-8')
                     for i, raw in enumerate(lines)]
    headings = [(i + 1, m.group(1)) for i, s in enumerate(decoded_lines)
                if (m := SCENE_HEADING.match(s.rstrip('\r\n')))]
    boundaries = sorted(set([1] + [n for n, _ in headings if n > 1]))
    segments = []
    for idx, start in enumerate(boundaries):
        end = boundaries[idx + 1] - 1 if idx + 1 < len(boundaries) else len(lines)
        if end < start:
            continue
        raw = b''.join(lines[start - 1:end])
        segments.append({
            'segment_id': f'seg-{idx + 1:04d}-{_sha(raw)[:12]}',
            'start_line': start, 'end_line': end,
            'heading': next((h for n, h in headings if n == start), None),
            'boundary_status': 'AMBIGUOUS',
            'segment_sha256': _sha(raw),
        })
    source['segments'] = segments
    source['status'] = 'INDEXED'
    return source


def index_corpus(incoming):
    root = Path(incoming).resolve(strict=True)
    files = []
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not (Path(directory) / d).is_symlink())
        for name in sorted(names):
            p = Path(directory) / name
            if p.suffix.lower() == '.md' and not p.is_symlink():
                files.append(index_file(root, p))
    return {'schema_version': '1.2.0-alpha1', 'kind': 'scene_candidate_index',
            'source_root': str(root), 'files': files}


def write_index(incoming, output):
    root = Path(incoming).resolve(strict=True)
    dest = Path(output).expanduser().resolve()
    if _within(dest, root) or dest == root:
        raise ValueError('output must be outside incoming tree')
    # Exclusive create; never overwrite an existing report.
    report = index_corpus(root)
    with dest.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--incoming', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    report = write_index(args.incoming, args.output)
    print(json.dumps({
        'files': len(report['files']),
        'indexed': sum(f['status'] == 'INDEXED' for f in report['files']),
        'unsupported_encoding': sum(f['status'] == 'UNSUPPORTED_ENCODING' for f in report['files']),
        'segments': sum(len(f['segments']) for f in report['files']),
        'output': args.output,
    }))


if __name__ == '__main__':
    main()
