

#!/usr/bin/env python3
"""Read-only Combat Cinderella episode inventory generator (V0.3)."""
import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

SEASON_DIR = re.compile(r'^Season-(-?\d+)$', re.I)
EPISODE = re.compile(r'(?<![A-Za-z0-9])(?:S(?P<season>-?\d{1,2})\s*[-_. ]?\s*)?E(?:P(?:ISODE)?)?\s*[-_. #]?\s*(?P<episode>\d{1,3})(?!\d)', re.I)
HEADER = re.compile(r'^\s*#{1,3}\s+(.+?)\s*$', re.M)
DATE = re.compile(r'(?<!\d)(20\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])(?!\d)')


def scan(root: Path):
    episodes = []
    documents = []
    unclassified = []
    for file in sorted(root.rglob('*.md')):
        if not file.is_file():
            continue
        relative = file.relative_to(root).as_posix()
        season = None
        for part in file.relative_to(root).parts[:-1]:
            m = SEASON_DIR.fullmatch(part)
            if m:
                season = int(m.group(1))
                break
        if season is None:
            continue
        stem = file.stem
        kind, classified_key = classify(relative)

        if kind in ('PLANNING', 'OUTLINE', 'TIMELINE', 'SPECIAL', 'EXTRA'):
            documents.append({
                'path': relative,
                'season': season,
                'kind': kind,
                'key': classified_key,
            })
            continue

        if kind == 'EPISODE':
            episode = int(classified_key.rsplit('E', 1)[1])
            match = None
        else:
            match = EPISODE.match(stem)

        if kind != 'EPISODE' and not match:
            # Read the first 16KB only for a possible episode heading.
            with file.open('r', encoding='utf-8', errors='replace') as f:
                head = f.read(16384)
            heading = HEADER.search(head)
            if heading:
                match = EPISODE.search(heading.group(1))
        if kind != 'EPISODE' and not match:
            unclassified.append({'path': relative, 'season': season, 'reason': 'episode_number_not_found'})
            continue
        embedded_season = match.group('season') if match else None
        warnings = []
        if embedded_season is not None and int(embedded_season) != season:
            warnings.append('season_directory_and_filename_disagree')
        if kind != 'EPISODE':
            episode = int(match.group('episode'))
        with file.open('r', encoding='utf-8', errors='replace') as f:
            head = f.read(16384)
        heading = HEADER.search(head)
        title = heading.group(1).strip() if heading else stem
        dates = sorted(set(m.group(0) for m in DATE.finditer(head)))
        episodes.append({
            'key': f'S{season:02d}E{episode:02d}' if season >= 0 else f'SNEG{abs(season):02d}E{episode:02d}',
            'season': season,
            'episode': episode,
            'path': relative,
            'title_candidate': title,
            'date_mentions_preview': dates,
            'story_date': None,
            'story_date_status': 'unverified',
            'warnings': warnings,
        })
    by_key = defaultdict(list)
    for e in episodes:
        by_key[e['key']].append(e['path'])
    duplicate_keys = {k: paths for k, paths in sorted(by_key.items()) if len(paths) > 1}
    return {
        'schema_version': '0.3.1',
        'source_root': str(root.resolve()),
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'summary': {
            'episode_files': len(episodes),
            'special_files': sum(d['kind'] == 'SPECIAL' for d in documents),
            'extra_files': sum(d['kind'] == 'EXTRA' for d in documents),
            'document_counts': dict(sorted(Counter(d['kind'] for d in documents).items())),
            'season_counts': dict(sorted(Counter(str(e['season']) for e in episodes).items(), key=lambda x: int(x[0]))),
            'unclassified_in_season_dirs': len(unclassified),
            'duplicate_episode_keys': len(duplicate_keys),
        },
        'episodes': episodes,
        'documents': documents,
        'unclassified': unclassified,
        'duplicate_keys': duplicate_keys,
    }


def markdown(report):
    s = report['summary']
    lines = ['# Story Architect — Episode Inventory V0.3.1', '', f"Source: `{report['source_root']}`", '',
             f"- Episode files: **{s['episode_files']}**",
             f"- Special files: **{s['special_files']}**",
             f"- Extra files: **{s['extra_files']}**",
             f"- Unclassified files in Season directories: **{s['unclassified_in_season_dirs']}**",
             f"- Duplicate episode keys: **{s['duplicate_episode_keys']}**", '',
             '## Episode candidates', '', '| Key | Title candidate | Path | Flags |', '|---|---|---|---|']
    for e in report['episodes']:
        clean = lambda x: str(x).replace('|', '\\|').replace('\n', ' ')
        lines.append(f"| {e['key']} | {clean(e['title_candidate'])} | `{e['path']}` | {', '.join(e['warnings'])} |")
    lines.extend(['', '## Duplicate keys', ''])
    for key, paths in report['duplicate_keys'].items():
        lines.append(f'- **{key}**: ' + ', '.join(f'`{p}`' for p in paths))
    if not report['duplicate_keys']:
        lines.append('None detected.')
    lines.extend(['', '## Unclassified files', ''])
    for item in report['unclassified']:
        lines.append(f"- `{item['path']}` — {item['reason']}")
    if not report['unclassified']:
        lines.append('None detected.')
    lines.extend(['', '> Dates mentioned in document previews are evidence candidates only, not verified story chronology.', ''])
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Incoming manuscript root (read only)')
    parser.add_argument('--output-dir', type=Path, required=True, help='Separate report directory')
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    out = args.output_dir.expanduser().resolve()
    if not root.is_dir():
        parser.error(f'not a directory: {root}')
    if out == root or root in out.parents:
        parser.error('output directory must be outside source tree')
    report = scan(root)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'episode-inventory.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (out / 'episode-inventory.md').write_text(markdown(report), encoding='utf-8')
    print(json.dumps(report['summary'], ensure_ascii=False, indent=2))
    print(f'Report: {out / "episode-inventory.md"}')


def classify(path):
    name = Path(path).stem
    parts = Path(path).parts

    if "Planning" in parts:
        return "PLANNING", None

    special = re.match(r"^S(\d+)SP(\d+)(?!\d)", name, re.I)
    if special:
        return "SPECIAL", f"S{int(special[1]):02d}SP{int(special[2]):02d}"

    extra = re.match(r"^S(\d+)Ex\+(\d+)(?!\d)", name, re.I)
    if extra:
        return "EXTRA", f"S{int(extra[1]):02d}EX+{int(extra[2])}"

    episode = re.match(r"^S(-?\d+)E(\d+)(?!\d)", name, re.I)
    if episode:
        return "EPISODE", f"S{int(episode[1]):02d}E{int(episode[2]):02d}"

    if re.search(r"時間線|Timeline|Calendar", name, re.I):
        return "TIMELINE", None

    if re.search(r"大綱|Outline|Mid-Arc|閱讀順序", name, re.I):
        return "OUTLINE", None

    return "OTHER", None

if __name__ == '__main__':
    main()
