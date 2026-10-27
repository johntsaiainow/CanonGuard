#!/usr/bin/env python3
"""Story Architect v0.1: read-only inventory and verified, additive backups."""
import argparse
import hashlib
import json
import os
import tarfile
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def collect(root):
    root = root.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError('root must be a directory')
    entries = []
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not (Path(directory) / d).is_symlink())
        for name in sorted(files):
            p = Path(directory) / name
            if p.suffix.lower() != '.md' or p.is_symlink() or not p.is_file():
                continue
            relative = p.relative_to(root).as_posix()
            entries.append({'path': relative, 'size': p.stat().st_size, 'sha256': digest(p)})
    return root, sorted(entries, key=lambda x: x['path'])


def manifest(root, entries):
    groups = defaultdict(list)
    for e in entries:
        groups[e['sha256']].append(e['path'])
    return {'format': 'story-architect-inventory-v1', 'root': str(root),
            'generated_at': datetime.now(timezone.utc).isoformat(),
            'count': len(entries), 'files': entries,
            'duplicates': [paths for paths in groups.values() if len(paths) > 1]}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')


def inventory(args):
    root, entries = collect(args.root)
    data = manifest(root, entries)
    if args.output:
        write_json(Path(args.output).expanduser(), data)
        print('Inventory:', args.output)
    else:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    print(f"Markdown: {len(entries)}, duplicate groups: {len(data['duplicates'])}")


def backup(args):
    root, entries = collect(args.root)
    destination = Path(args.destination).expanduser().resolve()
    if destination == root or root in destination.parents:
        raise ValueError('backup destination must be outside source root')
    destination.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    prefix = f'story-architect-{stamp}-{os.getpid()}'
    target = destination / f'{prefix}.tar.gz'
    record = destination / f'{prefix}.json'
    fd, temp_name = tempfile.mkstemp(prefix='.story-architect-', suffix='.tar.gz', dir=destination)
    os.close(fd)
    temp = Path(temp_name)
    try:
        data = manifest(root, entries)
        with tarfile.open(temp, 'w:gz', dereference=False) as archive:
            for e in entries:
                p = root / e['path']
                if p.is_symlink() or not p.is_file() or digest(p) != e['sha256']:
                    raise RuntimeError(f'source changed during backup: {p}')
                archive.add(p, arcname='wiki/' + e['path'], recursive=False)
        with tarfile.open(temp, 'r:gz') as archive:
            members = archive.getmembers()
            actual = {}
            for member in members:
                if not member.isfile() or not member.name.startswith('wiki/'):
                    raise RuntimeError('unexpected archive member')
                rel = member.name[5:]
                if rel in actual:
                    raise RuntimeError('duplicate archive path')
                f = archive.extractfile(member)
                if f is None:
                    raise RuntimeError('missing archive content')
                h = hashlib.sha256()
                for chunk in iter(lambda: f.read(1024 * 1024), b''):
                    h.update(chunk)
                actual[rel] = h.hexdigest()
            expected = {e['path']: e['sha256'] for e in entries}
            if actual != expected:
                raise RuntimeError('backup verification failed')
        data['archive_sha256'] = digest(temp)
        data['archive_name'] = target.name
        write_json(record, data)
        temp.rename(target)
        print('Backup:', target)
        print('Manifest:', record)
        print('Verified files:', len(entries))
        print('Archive SHA256:', data['archive_sha256'])
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    inv = commands.add_parser('inventory', help='Scan Markdown without modifying sources')
    inv.add_argument('--root', type=Path, required=True)
    inv.add_argument('--output', help='Create a new JSON inventory (will not overwrite)')
    inv.set_defaults(func=inventory)
    bak = commands.add_parser('backup', help='Create and verify a new Markdown snapshot')
    bak.add_argument('--root', type=Path, required=True)
    bak.add_argument('--destination', required=True)
    bak.set_defaults(func=backup)
    args = parser.parse_args()
    try:
        args.func(args)
    except (OSError, ValueError, RuntimeError, tarfile.TarError) as exc:
        parser.exit(1, f'ERROR: {exc}\n')


if __name__ == '__main__':
    main()
