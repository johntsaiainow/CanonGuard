#!/usr/bin/env python3
"""CanonGuard V1.0 RC2 read-only end-to-end acceptance runner.

Runs the existing unified CLI against the user's real corpus. No source or
registry file is written. Audit tamper probes use temporary copies only.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(root, extra=()):
    files = [p for p in root.rglob('*.md') if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve())]
    files += [p for p in extra if p and p.is_file()]
    return {str(p.resolve()): digest(p) for p in files}


def run_cli(cli, args):
    proc = subprocess.run([sys.executable, str(cli), *map(str, args)], capture_output=True, text=True, timeout=180)
    if proc.returncode:
        raise RuntimeError(f'exit={proc.returncode}; stderr={proc.stderr[:1000]}')
    return json.loads(proc.stdout)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--incoming', type=Path, required=True)
    p.add_argument('--cli', type=Path, required=True)
    p.add_argument('--registry', type=Path, required=True)
    p.add_argument('--structural-index', type=Path, required=True)
    p.add_argument('--scene-graph', type=Path, required=True)
    p.add_argument('--chronology', type=Path, required=True)
    p.add_argument('--snapshot', type=Path)
    p.add_argument('--ledger', type=Path)
    p.add_argument('--anchor', type=Path)
    p.add_argument('--output', type=Path, help='Write JSON report OUTSIDE the incoming manuscript tree')
    args = p.parse_args(argv)
    root = args.incoming.resolve(strict=True)
    cli = args.cli.resolve(strict=True)
    extra = [args.registry, args.structural_index, args.scene_graph, args.chronology, args.snapshot, args.ledger, args.anchor]
    before = inventory(root, extra)
    checks = []

    def check(name, fn):
        try:
            detail = fn()
            checks.append({'name': name, 'status': 'PASS', 'detail': detail})
        except Exception as exc:
            checks.append({'name': name, 'status': 'FAIL', 'detail': f'{type(exc).__name__}: {exc}'})

    def narrative(episode, term, character=None):
        command = ['query', '--incoming', root, '--episode', episode,
                   '--registry', args.registry, '--structural-index', args.structural_index,
                   '--scene-graph', args.scene_graph, '--chronology', args.chronology, '--limit', '1000']
        command += ['--character', character] if character else ['--text', term]
        return run_cli(cli, command)

    def carrie():
        result = narrative('S01E01', '', 'Carrie')
        assert result['mode'] == 'narrative' and result['scanned_files'] == 1
        assert result['matched_lines'] >= 9
        indexed = {r['source_line']: r for r in result['results']}
        for line, typ in [(16, 'PROLOGUE'), (255, 'CHAPTER'), (883, 'CHAPTER')]:
            record = indexed[line]
            assert record['character']['character_id'] == 'CC-CHR-001'
            assert record['character']['identity_verified'] is False
            assert record['structure']['node_type'] == typ
            assert record['scene']['status'] == 'NO_SCENE_NODE'
            assert record['chronology']['date_attribution_verified'] is False
            assert record['chronology']['document_date_reference_count'] == 2
        return {'matched_lines': result['matched_lines'], 'checked_lines': [16, 255, 883]}

    check('S01E01_CHAPTER_AND_CHARACTER', carrie)

    def across_seasons():
        # Discover real episode-labelled manuscripts rather than assume a fixed set.
        import re
        episodes = {}
        for file in root.rglob('*.md'):
            if file.is_symlink() or not file.is_file():
                continue
            m = re.search(r'S(\d{1,2})E(\d{1,3})', file.name, re.I)
            if m:
                season = int(m.group(1))
                episodes.setdefault(season, f'S{season:02d}E{int(m.group(2)):02d}')
        assert len(episodes) >= 2, f'expected >=2 numbered seasons; got {sorted(episodes)}'
        checked = []
        for season, episode in sorted(episodes.items()):
            result = narrative(episode, '的')
            assert result['mode'] == 'narrative' and result['scanned_files'] >= 1
            assert result['canon_conflict_verified'] is False
            assert result['story_order_verified'] is False
            checked.append({'season': season, 'episode': episode, 'matched_lines': result['matched_lines']})
        return checked

    check('CROSS_SEASON_NARRATIVE', across_seasons)

    def scenes():
        graph = json.loads(args.scene_graph.read_text(encoding='utf-8'))
        nodes = [n for n in graph.get('nodes', []) if n.get('node_kind') == 'CANONICAL_SCENE']
        assert nodes, 'no canonical scene nodes'
        target = next((n for n in nodes if n.get('episode_key', '').startswith('S02') and n.get('source_line', 0) > 0), nodes[0])
        episode = target['episode_key']
        file = root / target['source_path']
        assert file.is_file(), f'missing indexed manuscript {file}'
        line = file.read_bytes().splitlines()[target['source_line'] - 1].decode('utf-8', errors='replace')
        # Search a short, nonempty literal from indexed line. Query results may be capped;
        # restrict to the episode, and check that at least one scene annotation exists.
        needle = line.strip()[:12]
        if not needle:
            needle = '的'
        result = narrative(episode, needle)
        assert result['scanned_files'] >= 1
        assert result['matched_lines'] >= 1, f'indexed scene heading not found for {episode}'
        assert any(r.get('scene', {}).get('status') == 'NEAREST_PRECEDING_UNVERIFIED' for r in result['results']), 'no scene annotation'
        return {'episode': episode, 'scene_id': target['node_id'], 'matched_lines': result['matched_lines']}

    check('CANONICAL_SCENE_LOOKUP', scenes)

    def encoding():
        sys.path.insert(0, str(cli.parent))
        from source_integrity import load_source
        expected = [('S0E06', 6), ('S0E09', 4), ('S2E05', 6)]
        observed = []
        for prefix, minimum in expected:
            candidates = [f for f in root.rglob('*.md') if f.name.startswith(prefix)]
            assert len(candidates) == 1, f'{prefix}: expected one manuscript, got {len(candidates)}'
            source = load_source(candidates[0])
            invalid = source['invalid_line_numbers']
            assert len(invalid) >= minimum, f'{prefix}: expected >= {minimum} invalid lines; got {len(invalid)}'
            assert source['source_sha256'] == digest(candidates[0])
            observed.append({'manuscript': prefix, 'invalid_lines': invalid})
        return observed

    check('INVALID_UTF8_RECOVERY', encoding)

    if all((args.snapshot, args.ledger, args.anchor)):
        def continuity():
            result = run_cli(cli, ['continuity', '--incoming', root, '--snapshot', args.snapshot,
                                   '--ledger', args.ledger, '--anchor', args.anchor,
                                   '--subject', 'Banshee', '--episode', 'S02E07'])
            assert result['mode'] == 'continuity'
            assert result['audit']['status'] == 'AUDIT_INTEGRITY_VERIFIED'
            assert result['matched_case_count'] == 1 and result['matched_evidence_count'] == 6
            assert all(e['provenance_status'] == 'VERIFIED' for c in result['cases'] for e in c['evidence'])
            assert all(c['canon_conflict_verified'] is False for c in result['cases'])
            return {'case_count': 1, 'verified_evidence': 6}

        check('AUDITED_CONTINUITY_PROVENANCE', continuity)

        def tamper(which):
            with tempfile.TemporaryDirectory(prefix='canonguard-rc2-') as temp:
                copied = {}
                for key in ('snapshot', 'ledger', 'anchor'):
                    original = getattr(args, key)
                    dest = Path(temp) / (key + '.json')
                    dest.write_bytes(original.read_bytes())
                    copied[key] = dest
                target = copied[which]
                data = json.loads(target.read_text(encoding='utf-8'))
                data['_rc2_tamper_probe'] = True
                target.write_text(json.dumps(data), encoding='utf-8')
                proc = subprocess.run([sys.executable, str(cli), 'continuity', '--incoming', str(root),
                                       '--snapshot', str(copied['snapshot']), '--ledger', str(copied['ledger']),
                                       '--anchor', str(copied['anchor']), '--subject', 'Banshee'],
                                      capture_output=True, text=True, timeout=180)
                assert proc.returncode != 0, f'{which} tampering was accepted'
                return {'tampered_copy': which, 'rejected_exit_code': proc.returncode}

        for name in ('snapshot', 'ledger', 'anchor'):
            check('REJECT_TAMPERED_' + name.upper(), lambda name=name: tamper(name))
    else:
        checks.append({'name': 'AUDITED_CONTINUITY_AND_TAMPER', 'status': 'SKIP', 'detail': 'snapshot, ledger and anchor are all required'})

    after = inventory(root, extra)
    check('READ_ONLY_SOURCE_AND_INDEX_INTEGRITY', lambda: {'files_checked': len(before)} if before == after else (_ for _ in ()).throw(AssertionError('source/index hash inventory changed')))
    report = {'version': '1.0-rc2-e2e', 'checks': checks,
              'summary': {status: sum(c['status'] == status for c in checks) for status in ('PASS', 'FAIL', 'SKIP')},
              'read_only': before == after}
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        dest = args.output.resolve()
        if dest.is_relative_to(root) or any(dest == Path(path) for path in before):
            raise ValueError('report output must not overwrite a source or input index')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(output + '\n', encoding='utf-8')
    print(output)
    return 0 if report['summary']['FAIL'] == 0 and report['summary']['SKIP'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
