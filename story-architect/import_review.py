#!/usr/bin/env python3
"""Story Architect V0.2.1: read-only Markdown import review."""
import argparse
import difflib
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ID_RE = re.compile(r'(?<![A-Za-z0-9])CC[-_](CHR|EQP|EQ|ARM|WPN|SHIP)[-_]?(\d+)([A-Za-z]?(?=[-_.]|$))', re.I)
LEGACY = re.compile(r'^cc[-_]chr[-_]?(001combat|002shadow)(?:[-_.]|$)', re.I)

def extract_id(name):
    m = ID_RE.search(name)
    if m:
        typ, number, suffix = m.groups()
        return f'CC-{typ.upper()}-{number}{suffix.upper()}'
    m = LEGACY.match(name)
    if m:
        return {'001combat': 'CC-CHR-001', '002shadow': 'CC-CHR-002'}[m.group(1).lower()]
    return None

def collect(root):
    files = []
    for path in sorted(root.rglob('*.md')):
        if path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        data = path.read_bytes()
        files.append({'path': relative, 'id': extract_id(path.name), 'sha256': hashlib.sha256(data).hexdigest(), 'text': data.decode('utf-8', errors='replace')})
    return files

def role(path):
    return 'entity' if path.startswith('entities/') else 'reference'

def identity(path, old_side):
    """Canonical relative document identity, independent of old entities/ prefix."""
    parts = Path(path).parts
    if old_side and parts and parts[0].lower() == 'entities':
        parts = parts[1:]
    return '/'.join(part.casefold() for part in parts)


def compare_pair(a, b, max_diff_lines):
    same = a['sha256'] == b['sha256']
    pair = {'old': a['path'], 'new': b['path'],
            'status': 'IDENTICAL' if same else 'MODIFIED',
            'old_sha256': a['sha256'], 'new_sha256': b['sha256']}
    if not same:
        diff = list(difflib.unified_diff(
            a['text'].splitlines(), b['text'].splitlines(),
            fromfile='OLD/' + a['path'], tofile='NEW/' + b['path'],
            lineterm=''))
        pair.update(diff_lines_total=len(diff),
                    diff_preview=diff[:max_diff_lines],
                    diff_truncated=len(diff) > max_diff_lines)
    return pair


def analyze(old, new, max_diff_lines):
    old_by_id = defaultdict(list)
    new_by_id = defaultdict(list)
    for f in old:
        if f['id']:
            old_by_id[f['id']].append(f)
    for f in new:
        if f['id']:
            new_by_id[f['id']].append(f)
    records = []
    for entity_id in sorted(set(old_by_id) | set(new_by_id)):
        old_candidates = old_by_id.get(entity_id, [])
        new_candidates = new_by_id.get(entity_id, [])
        primary = [f for f in old_candidates if role(f['path']) == 'entity']
        references = [f['path'] for f in old_candidates if role(f['path']) != 'entity']
        pairs = []
        unmatched_old = []
        unmatched_new = []
        if not old_candidates:
            status = 'NEW_ID'
        elif not new_candidates:
            status = 'OLD_ONLY_ID'
        else:
            old_keys = defaultdict(list)
            new_keys = defaultdict(list)
            for f in primary:
                old_keys[identity(f['path'], True)].append(f)
            for f in new_candidates:
                new_keys[identity(f['path'], False)].append(f)
            # Exact normalized relative-path matching only. Never guess by ID alone
            # if multiple candidates remain; preserve all candidates for review.
            for key in sorted(set(old_keys) & set(new_keys)):
                if len(old_keys[key]) == 1 and len(new_keys[key]) == 1:
                    pairs.append(compare_pair(old_keys[key][0], new_keys[key][0], max_diff_lines))
            paired_old = {p['old'] for p in pairs}
            paired_new = {p['new'] for p in pairs}
            unmatched_old = [f['path'] for f in primary if f['path'] not in paired_old]
            unmatched_new = [f['path'] for f in new_candidates if f['path'] not in paired_new]
            # Preserve legacy single-candidate matching when the files moved.
            if not pairs and len(primary) == len(new_candidates) == 1:
                pairs.append(compare_pair(primary[0], new_candidates[0], max_diff_lines))
                unmatched_old = []
                unmatched_new = []
            if unmatched_old or unmatched_new or not pairs:
                status = 'AMBIGUOUS_MATCH'
            elif all(p['status'] == 'IDENTICAL' for p in pairs):
                status = 'IDENTICAL'
            else:
                status = 'MODIFIED'
        rec = {'id': entity_id, 'status': status,
               'old_primary': [f['path'] for f in primary],
               'old_references': references,
               'new_files': [f['path'] for f in new_candidates],
               'pairs': pairs,
               'unmatched_old_primary': unmatched_old,
               'unmatched_new_files': unmatched_new}
        # Backward compatibility for existing one-pair report consumers.
        if len(pairs) == 1 and pairs[0]['status'] == 'MODIFIED':
            rec.update({k: pairs[0][k] for k in
                        ('diff_lines_total', 'diff_preview', 'diff_truncated')})
        records.append(rec)
    old_no_id = [f['path'] for f in old if not f['id']]
    new_no_id = [f['path'] for f in new if not f['id']]
    return {'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'summary': {'old_markdown': len(old), 'new_markdown': len(new),
                        'statuses': {k: sum(r['status'] == k for r in records)
                                     for k in ['NEW_ID', 'OLD_ONLY_ID', 'AMBIGUOUS_MATCH', 'IDENTICAL', 'MODIFIED']},
                        'matched_document_pairs': sum(len(r['pairs']) for r in records),
                        'old_without_filename_id': len(old_no_id),
                        'new_without_filename_id': len(new_no_id)},
            'entities': records,
            'unmatched_files': {'old_without_filename_id': old_no_id,
                                'new_without_filename_id': new_no_id},
            'limitations': ['Matches filename IDs and normalized relative document paths only.',
                            'Single-candidate IDs retain legacy moved-file matching.',
                            'A modified file is not automatically a canon contradiction.',
                            'Old references are evidence, not overwrite targets.',
                            'No source Markdown files are changed.']}

def markdown(report):
    s = report['summary']
    lines = ['# Story Architect V0.2.1 — Import Review', '', 'Read-only deterministic comparison; no canon changes.', '', f"- Old Markdown: **{s['old_markdown']}**", f"- New Markdown: **{s['new_markdown']}**"]
    for key, count in s['statuses'].items():
        lines.append(f'- {key}: **{count}**')
    lines += [f"- Old files without filename ID: **{s['old_without_filename_id']}**", f"- New files without filename ID: **{s['new_without_filename_id']}**", '', '## Entity matches', '']
    for r in report['entities']:
        lines += [f"### {r['id']} — {r['status']}", '', f"- Old primary: {', '.join(r['old_primary']) or '(none)'}", f"- New: {', '.join(r['new_files']) or '(none)'}"]
        if r['old_references']:
            lines.append('- Old references: ' + ', '.join(r['old_references']))
        for pair in r['pairs']:
            lines.append(f"- Matched: `{pair['old']}` → `{pair['new']}` ({pair['status']})")
            if 'diff_preview' in pair:
                lines += ['', '```diff', *pair['diff_preview'], '```']
                if pair['diff_truncated']:
                    lines.append(f"Diff preview truncated; {pair['diff_lines_total']} total lines.")
        if r['unmatched_old_primary']:
            lines.append('- Unmatched old primary: ' + ', '.join(r['unmatched_old_primary']))
        if r['unmatched_new_files']:
            lines.append('- Unmatched new files: ' + ', '.join(r['unmatched_new_files']))
        lines.append('')
    lines += ['## Files without filename IDs', '', 'These files have not been matched by content or meaning.', '']
    for side in ('old_without_filename_id','new_without_filename_id'):
        lines += [f'### {side}', '']
        lines += ['- '+p for p in report['unmatched_files'][side]] or ['(none)']
        lines.append('')
    lines += ['## Limitations', ''] + ['- '+v for v in report['limitations']]
    return '\n'.join(lines) + '\n'

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--old', type=Path, required=True)
    p.add_argument('--new', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--max-diff-lines', type=int, default=120)
    a = p.parse_args()
    old, new, out = a.old.expanduser().resolve(), a.new.expanduser().resolve(), a.output_dir.expanduser().resolve()
    if not old.is_dir() or not new.is_dir():
        p.error('Both --old and --new must be existing directories')
    if old == new or old in new.parents or new in old.parents:
        p.error('Old and new roots must be separate')
    if a.max_diff_lines < 1:
        p.error('--max-diff-lines must be positive')
    if out == old or out == new or old in out.parents or new in out.parents:
        p.error('Output directory must be outside both source roots')
    report = analyze(collect(old), collect(new), a.max_diff_lines)
    out.mkdir(parents=True, exist_ok=True)
    (out/'import-review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (out/'import-review.md').write_text(markdown(report), encoding='utf-8')
    print('Report:', out/'import-review.md')
    print('JSON:', out/'import-review.json')
    print('Summary:', json.dumps(report['summary'], ensure_ascii=False))

if __name__ == '__main__':
    main()
