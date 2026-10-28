#!/usr/bin/env python3
"""V0.9.3: read-only cross-document continuity evidence review.

Finds opposing *literal status mentions* across episode-labelled Markdown files.
Not a canon verdict and not a story chronology inference.
"""
import argparse
import json
import re
from pathlib import Path
from source_integrity import load_source

STATUS_PATTERNS = {
    'NOT_COMPLETED': re.compile(r'尚未出廠|還沒出廠|未出廠|尚未完成|仍在研發|研發授權|PROTOTYPE DEVELOPMENT AUTHORIZED', re.I),
    'OPERATIONAL_MENTION': re.compile(r'駕駛艙|俯衝|墜落|墜毀|殘骸|相位防護|電子戰協同|正式部署|投入實戰|參戰|起飛|穿過|相位系統', re.I),
}
EPISODE_RE = re.compile(r'(?i)(?<![A-Za-z0-9])S0?(\d{1,2})E0?(\d{1,2})(?!\d)')


def extract_episode(filename):
    m = EPISODE_RE.search(filename)
    return f'S{int(m.group(1)):02d}E{int(m.group(2)):02d}' if m else None


def review(incoming, *, subject='Banshee', max_evidence=2000, recover_invalid_utf8=False):
    incoming = Path(incoming).resolve()
    if not incoming.is_dir():
        raise ValueError(f'incoming directory does not exist: {incoming}')
    if not subject.strip() or max_evidence < 1:
        raise ValueError('subject must be nonempty and max_evidence positive')
    subject_rx = re.compile(r'(?<![A-Za-z0-9_])' + re.escape(subject) + r'(?![A-Za-z0-9_])', re.I)
    evidence = []
    diagnostics = []
    scanned_files = 0
    for path in sorted(incoming.rglob('*.md')):
        if path.is_symlink() or not path.is_file():
            continue
        episode = extract_episode(path.stem)
        if episode is None:
            continue
        scanned_files += 1
        source = None
        if recover_invalid_utf8:
            source = load_source(path)
            lines = [(entry['number'], entry['text'], entry) for entry in source['lines']]
            if source['invalid_line_numbers']:
                diagnostics.append({'source_path': path.relative_to(incoming).as_posix(),
                                    'issue': 'INVALID_UTF8_RECOVERED',
                                    'invalid_line_numbers': source['invalid_line_numbers'],
                                    'source_sha256': source['source_sha256']})
        else:
            try:
                lines = [(n, line, None) for n, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1)]
            except UnicodeDecodeError as exc:
                diagnostics.append({'source_path': path.relative_to(incoming).as_posix(), 'issue': 'INVALID_UTF8', 'byte_offset': exc.start})
                continue
        for n, line, entry in lines:
            if not subject_rx.search(line):
                continue
            for status, pattern in STATUS_PATTERNS.items():
                match = pattern.search(line)
                if match:
                    record = {'episode_key': episode, 'source_path': path.relative_to(incoming).as_posix(), 'source_line': n, 'status_mention': status, 'trigger_text': match.group(0), 'source_text': line.strip()}
                    if source is not None:
                        record.update(source_sha256=source['source_sha256'], source_line_sha256=entry['raw_sha256'],
                                      source_line_encoding_valid=entry['encoding_valid'])
                    evidence.append(record)
                    if len(evidence) >= max_evidence:
                        diagnostics.append({'issue': 'EVIDENCE_LIMIT_REACHED', 'limit': max_evidence})
                        break
            if len(evidence) >= max_evidence:
                break
        if len(evidence) >= max_evidence:
            break
    evidence.sort(key=lambda x: (x['episode_key'], x['source_path'], x['source_line'], x['status_mention']))
    groups = {status: [e for e in evidence if e['status_mention'] == status] for status in STATUS_PATTERNS}
    # Cross-document contrast only. Multiple mentions in one document are not cross-document evidence.
    pairs = []
    for a in groups['NOT_COMPLETED']:
        for b in groups['OPERATIONAL_MENTION']:
            if a['source_path'] != b['source_path']:
                pairs.append({'left': a, 'right': b, 'review_status': 'REVIEW_REQUIRED', 'story_order_verified': False, 'canon_conflict_verified': False})
    return {'version': '0.9.3', 'read_only': True, 'subject': subject, 'scanned_files': scanned_files, 'evidence_count': len(evidence), 'evidence': evidence, 'candidate_count': len(pairs), 'candidates': pairs, 'diagnostics': diagnostics, 'limitations': ['literal_same_line_subject_only', 'no_story_chronology_inference', 'no_version_precedence', 'no_automatic_canon_verdict']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--incoming', default=str(Path.home() / 'StoryArchitect-Staging/Combat-Cinderella/incoming'))
    parser.add_argument('--subject', default='Banshee')
    parser.add_argument('--max-evidence', type=int, default=2000)
    args = parser.parse_args()
    print(json.dumps(review(args.incoming, subject=args.subject, max_evidence=args.max_evidence), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
