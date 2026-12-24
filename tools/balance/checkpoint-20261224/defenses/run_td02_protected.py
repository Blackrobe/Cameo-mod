"""Run one frozen TD02 arm against the exact protected 93107 asset fixture."""
import argparse
import hashlib
import json
import os
import pathlib
import runpy
import sys
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PROBE = ROOT / 'foreman' / 'td02-native-probes.json'
BASE = HERE / 'native-gdi-protected-direct-attack-93107'
PLAN = HERE / 'asset-plan-native-gdi-baseline-r2'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def run(arm, out):
    if arm not in ('flat', 'pct'):
        raise ValueError('arm must be flat or pct')
    overlay = ROOT / 'foreman' / f'td02-{arm}-private' / 'mods'
    manifest = load(PROBE)
    probe = manifest['arms'][arm]
    dev = ROOT / 'harness' / f'td-rifle-02-{arm}-dev'
    mod = dev / 'mods' / 'cameo'
    actual = {}
    for rel, expected in probe['delta'].items():
        path = dev / pathlib.Path(rel)
        digest = sha(path)
        if digest != expected['after']:
            raise ValueError(f'Frozen {arm} overlay mismatch: {rel} {digest}')
        actual[rel] = digest
    if out.exists():
        raise ValueError(f'Output already exists: {out}')

    sys.path.insert(0, str(ROOT / 'harness'))
    import arena_batch as h
    h.arena.DEV = dev
    frozen = None

    def checked_fingerprint():
        nonlocal frozen
        rules = hashlib.sha256()
        files = []
        for path in sorted(mod.rglob('*.yaml')):
            relative = path.relative_to(mod)
            if relative.parts and relative.parts[0] == 'maps':
                continue
            data = path.read_bytes()
            rules.update(relative.as_posix().encode() + b'\0' + data)
            files.append((relative.as_posix(), sha(path), len(data), path.stat().st_mtime_ns))
        binaries = hashlib.sha256()
        dlls = []
        for path in sorted(dev.glob('OpenRA*.dll')):
            data = path.read_bytes()
            binaries.update(path.name.encode() + b'\0' + data)
            dlls.append((path.name, sha(path), len(data), path.stat().st_mtime_ns))
        state = (tuple(files), tuple(dlls))
        if frozen is None:
            frozen = state
        elif state != frozen:
            raise ValueError('TD02 overlay or runtime changed during the run')
        return rules.hexdigest(), binaries.hexdigest()

    expected_rules = probe['trial']
    rules_hash, dll_hash = checked_fingerprint()
    if rules_hash != expected_rules:
        raise ValueError(f'Unexpected {arm} rule fingerprint: {rules_hash}')
    if dll_hash != '9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9':
        raise ValueError(f'Unexpected DEV DLL fingerprint: {dll_hash}')
    h.checked_fingerprint = checked_fingerprint
    h._fingerprint = h._stat = None

    base_setup = load(BASE / 'setup.json')
    if base_setup['seed'] != 93107 or base_setup['plan_sha256'] != load(PLAN / 'plan.json')['sha256']:
        raise ValueError('Stock 93107 baseline plan or seed changed')
    records = load(PLAN / 'plan.json')['batches'][0]['records']
    fixtures = [h.fixture(r) + [r['asset'], int(r.get('power_per_actor', 0)),
                int(r.get('asset_power', 0)), int(r.get('asset_defense_count', r['count']))]
                for r in records]
    if load(BASE / 'fixtures.json') != fixtures:
        raise ValueError('Stock 93107 fixtures differ from the frozen plan')

    os.environ['CAMEO_DEFENSE_VARIANT'] = 'baseline'
    os.environ['CAMEO_DEFENSE_ATTACK_ASSET'] = '1'
    os.environ['CAMEO_DEFENSE_DEV_ROOT'] = str(dev)
    os.environ.pop('CAMEO_DEFENSE_CONTROL', None)
    argv = ['powered_asset_native_gdi.py', 'run', '--plan', str(PLAN), '--batch', '0',
            '--seed', '93107', '--out', str(out)]
    start = datetime.now(timezone.utc)
    runpy.run_path(str(HERE / 'powered_asset_native_gdi.py'), run_name='__main__', init_globals={})
    # runpy uses sys.argv, so restore it in a finally block around this call.
    receipt = load(out / 'receipt.json')
    setup = load(out / 'setup.json')
    if setup['rules_hash'] != expected_rules or setup['dll_hash'] != dll_hash:
        raise ValueError('Trial rules or DLL fingerprint mismatch')
    if setup['seed'] != 93107 or setup['plan_sha256'] != base_setup['plan_sha256']:
        raise ValueError('Trial seed or plan differs from 93107 baseline')
    if setup['fixtures_sha256'] != base_setup['fixtures_sha256'] or setup['factions'] != base_setup['factions']:
        raise ValueError('Trial fixture or factions differ from 93107 baseline')
    for name in ('map.bin', 'map.png', 'map.yaml', 'rules.yaml', 'test.lua'):
        if setup['map_hashes'][name] != base_setup['map_hashes'][name]:
            raise ValueError(f'Trial map/Lua differs from 93107 baseline: {name}')
    evidence = dict(arm=arm, status='verified', seed=93107, rules_hash=rules_hash, dll_hash=dll_hash,
        engine_dir=str(dev), mod_search_path=str(dev / 'mods'), input_probe_receipt=probe['receipt'],
        overlay_files=actual, baseline_run=str(BASE), same_seed=True, same_fixtures=True,
        same_map_lua_rules=True, same_factions=True, started_utc=start.isoformat(),
        ended_utc=receipt['ended_utc'], wall_seconds=receipt['active_seconds'],
        map_hashes=setup['map_hashes'], fixtures_sha256=setup['fixtures_sha256'])
    (out / 'td02-overlay-evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--arm', choices=['flat', 'pct'], required=True)
    parser.add_argument('--out', type=pathlib.Path, required=True)
    args = parser.parse_args()
    # powered_asset_native_gdi.py owns the shared h.run validation path.
    global_argv = sys.argv
    try:
        sys.argv = ['powered_asset_native_gdi.py', 'run', '--plan', str(PLAN), '--batch', '0',
                    '--seed', '93107', '--out', str(args.out.resolve())]
        run(args.arm, args.out.resolve())
    finally:
        sys.argv = global_argv

if __name__ == '__main__':
    main()
