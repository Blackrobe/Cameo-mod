"""Plan, run and validate isolated Cameo unit arena batches. Run only with a driver slot."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import struct
import time
from datetime import datetime, timezone
from types import SimpleNamespace
from collections import defaultdict

ROOT = Path.home() / 'repo' / 'Cameo-mod'
sys.path.insert(0, str(ROOT / 'tools' / 'balance'))
import unit_arena as arena

# A private copy prevents another worker's logs or binaries changing under us.
HERE = Path(__file__).resolve().parent
arena.DEV = Path(os.environ.get('CAMEO_ARENA_DEV', str(HERE / 'dev-bin'))).resolve()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def ident(s):
    s = s.strip().lower()
    require(re.fullmatch(r'[a-z0-9_.-]+', s), f'Invalid identifier: {s!r}')
    return s


def items(s):
    return [x.strip().lower() for x in (s or '').split('|') if x.strip()]


def price(row):
    try:
        return int(row['cost'])
    except (ValueError, KeyError):
        return 0


ROOM_TRAITS = set('Cloak DetectCloakedMultiplier GainsExperience MindControllableCA Mobile '
                  'ProductionCostMultiplier ProductionTimeMultiplier AutoTarget AutoTargetPriority '
                  'AttackFrontal AttackTurreted Turreted DetectCloaked Captures AmmoPool '
                  'ReloadAmmoPool ReloadAmmoPoolCA AttackMultiTurreted AttackFrontalCharged '
                  'AttackTurretedCharged'.split())


def room_safe(row):
    try:
        reach = float(row.get('range', ''))
    except ValueError:
        return False
    return (row.get('kind', '').lower() in ('inf', 'veh') and 0 < reach <= 8
            and set(items(row.get('traits'))) <= {x.lower() for x in ROOM_TRAITS})


def passive_structure(row):
    return (row.get('kind', '').lower() == 'bld' and row.get('class', '').lower() == 'structure'
            and not row.get('attack', '').strip() and not row.get('weapons', '').strip())


def cap(row):
    raw = row.get('build_limit', '').strip()
    return min(16, int(raw)) if raw.isdigit() and int(raw) > 0 else 16


def effective_kind(row):
    return 'air' if 'aircraft' in items(row.get('traits')) else row.get('kind', '').lower()


def sizes(a, b, budget, maxa=16, maxb=16):
    """Closest affordable groups, <=5% mismatch. Preserve explicit failures."""
    if min(a, b, budget) <= 0:
        return None
    target = max(max(a, b), min(budget, maxa*a, maxb*b))
    options = []
    for n in range(1, maxa+1):
        for m in range(1, maxb+1):
            x, y = n*a, m*b
            if abs(x-y)*20 <= min(x, y):
                options.append((abs(x-target)+abs(y-target), abs(x-y), n+m, n, m))
    return min(options)[-2:] if options else None


def read_actors(path):
    result = {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            key = ident(row['actor_id'])
            require(key not in result, f'Duplicate actor: {key}')
            result[key] = row
    return result


def choose_pairs(key, actors, roles):
    row = actors[key]
    pairs = []
    for field, role in [('intended_targets', 'intended'), ('counters', 'counter'), ('peers', 'peer')]:
        if role not in roles:
            continue
        candidates = [x for x in items(row.get(field)) if x in actors and x != key
                      and price(actors[x]) > 0 and items(actors[x].get('factions'))
                      and (actors[x].get('arena', 'direct').strip().lower() == 'direct'
                           or (role == 'intended' and passive_structure(actors[x])))
                      and sizes(price(row), price(actors[x]), 3000, cap(row), cap(actors[x]))]
        if candidates:
            pairs.append((min(candidates, key=lambda x: (abs(price(actors[x])-price(row)), x)), role))
    return pairs


def plan(args):
    out = args.out.resolve()
    require(not out.exists(), 'Output must be new')
    actors = read_actors(args.actors)
    ids = args.ids or (args.ids_file.read_text(encoding='utf-8-sig').splitlines() if args.ids_file else None)
    keys = [ident(x) for x in ids if x.strip()] if ids else sorted(actors)
    require(len(keys) == len(set(keys)), 'Duplicate requested IDs')
    overrides = defaultdict(list)
    if args.pairs:
        with args.pairs.open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                a, b = ident(r['actor_id']), ident(r['opponent'])
                role = r['role'].strip().lower()
                require(a in actors and b in actors and a != b and role in ('intended', 'counter', 'peer'),
                        f'Invalid pair {r}')
                overrides[a].append((b, role, r))
    prior = defaultdict(set)
    for root in args.exclude_runs or []:
        for f in root.rglob('actor_receipts.json'):
            for r in load(f):
                prior[(r['actor_id'],r['opponent'],r['role'])].add((r['gap'],r['orientation']))
    groups = defaultdict(list)
    skipped = []
    for key in keys:
        require(key in actors, f'Unknown actor: {key}')
        row = actors[key]
        if ('class' in row and row['class'].strip().lower() != 'combat') or (
                'arena' in row and row['arena'].strip().lower() != 'direct'):
            skipped.append(dict(actor_id=key, reason='outside_direct_combat'))
            continue
        choices = overrides.get(key)
        if not choices:
            if args.pairs:
                skipped.append(dict(actor_id=key, reason='not_in_curated_pairs')); continue
            choices = [(x,role,None) for x,role in choose_pairs(key, actors, args.roles)]
        if not choices:
            skipped.append(dict(actor_id=key, reason='no_peer'))
        for peer, role, curated in choices:
            if len(prior[(key,peer,role)]) == 4:
                skipped.append(dict(actor_id=key, opponent=peer, reason='already_sampled')); continue
            p = actors[peer]
            if ('arena' in p and p['arena'].strip().lower() != 'direct'
                    and not (role == 'intended' and passive_structure(p))):
                skipped.append(dict(actor_id=key, opponent=peer, reason='opponent_outside_direct'))
                continue
            fa, fb = items(row.get('factions')), items(p.get('factions'))
            n_m = sizes(price(row), price(p), args.budget, cap(row), cap(p))
            if curated and curated.get('subject_count') and curated.get('opponent_count'):
                n,m=int(curated['subject_count']),int(curated['opponent_count'])
                require(1<=n<=cap(row) and 1<=m<=cap(p) and abs(n*price(row)-m*price(p))*20<=min(n*price(row),m*price(p)),
                        f'Invalid curated counts: {key} vs {peer}')
                n_m=(n,m)
            ka, kb = effective_kind(row), effective_kind(p)
            kinds = ('inf', 'veh', 'air', 'nav', 'bld', 'def')
            if ka not in kinds or kb not in kinds or (('nav' in (ka, kb)) and not (ka == kb == 'nav')):
                skipped.append(dict(actor_id=key, opponent=peer, reason='unsupported_kind_or_shoreline'))
                continue
            if not row.get('hp', '').isdigit() or not p.get('hp', '').isdigit() or min(int(row['hp']), int(p['hp'])) <= 0:
                skipped.append(dict(actor_id=key, opponent=peer, reason='missing_hp'))
                continue
            if not fa or not fb or not n_m:
                skipped.append(dict(actor_id=key, opponent=peer, reason='missing_faction_or_comparable_price'))
                continue
            # Prefer native faction when multiple are listed; sorted choice is deterministic.
            factions = (fa[0], fb[0])
            n, m = n_m
            safe = room_safe(row) and room_safe(p)
            groups[(factions, 'water' if ka == 'nav' else 'land', safe)].append(dict(
                actor_id=key, opponent=peer, role=role, count=n, enemy_count=m,
                cost=price(row), enemy_cost=price(p), kind=ka, enemy_kind=kb,
                hp=int(row['hp']), enemy_hp=int(p['hp']), subject_cap=cap(row), opponent_cap=cap(p),
                spend_gap_pct=round(abs(n*price(row)-m*price(p))*100/min(n*price(row),m*price(p)), 3),
                category=(curated or {}).get('category',''), case=(curated or {}).get('case',''),
                prediction=(curated or {}).get('prediction','')))
    # Mirror controls use the same owner faction on both sides. One per faction and terrain.
    if not args.no_controls:
        controls = {}
        for (factions, terrain, safe), pairs in sorted(groups.items()):
            for pair in pairs:
                key = (factions[0], terrain)
                if key not in controls:
                    controls[key] = (safe, dict(pair, opponent=pair['actor_id'], role='control',
                                         enemy_count=pair['count'], enemy_cost=pair['cost'],
                                         enemy_kind=pair['kind'], enemy_hp=pair['hp'],
                                         opponent_cap=pair['subject_cap'], spend_gap_pct=0))
        for (faction, terrain), (safe, pair) in controls.items():
            groups[((faction, faction), terrain, safe)].append(pair)
    batches = []
    for (factions, terrain, safe), pairs in sorted(groups.items()):
        for start in range(0, len(pairs), 12):
            records = []
            for pair in pairs[start:start+12]:
                for gap in (4, 12):
                    for orientation in (1, -1):
                        records.append(dict(pair, gap=gap, orientation=orientation))
            batches.append(dict(index=len(batches), factions=list(factions), terrain=terrain,
                                room_safe=safe, records=records))
    # Large batches amortize startup. Stable tie breaks keep the plan reproducible.
    batches.sort(key=lambda b: (-len(b['records']), b['factions'], b['terrain'], b['room_safe']))
    for index, batch in enumerate(batches):
        batch['index'] = index
    out.mkdir(parents=True)
    document = dict(version=1, budget=args.budget, batches=batches, skipped=skipped)
    document['sha256'] = digest(document)
    dump(out / 'plan.json', document)
    print(f'{len(batches)} batches, {sum(len(b["records"]) for b in batches)} rounds, {len(skipped)} skipped')


def read_plan(folder):
    p = load(folder / 'plan.json')
    checksum = p.pop('sha256')
    require(p['version'] == 1 and checksum == digest(p), 'Plan checksum mismatch')
    return p, checksum


def fixture(r):
    return [r['actor_id'], r['count'], r['opponent'], r['enemy_count'], r['gap'], r['orientation'],
            lua_kind(r['kind']), lua_kind(r['enemy_kind'])]


def lua_kind(kind):
    return 'fixed' if kind in ('bld', 'def') else kind


def render(cases, rooms=1):
    template = (HERE / ('arena_batch.lua' if rooms == 1 else 'arena_rooms.lua')).read_text(encoding='utf-8')
    require(template.count('FIXTURES') == 1, 'Invalid Lua template')
    return template.replace('ROOM_COUNT', str(rooms)).replace('FIXTURES', json.dumps(cases).replace('[', '{').replace(']', '}'))


def water_map(path):
    n = 98*98
    header = struct.pack('<BHHIII', 2, 98, 98, 17, 0, 17+3*n)
    path.write_bytes(header + struct.pack('<HB', 256, 0)*n + bytes(2*n))


def parse_events(log, records):
    lines = [s for s in log.splitlines() if s.startswith('BATCH_')]
    pos, last = 0, -1

    def take(kind):
        nonlocal pos
        require(pos < len(lines) and lines[pos].startswith(kind+' '), f'Missing {kind} at {pos}')
        line = lines[pos]; pos += 1
        return line[len(kind)+1:].split(',')

    output = []
    for i in range(len(records)+1):
        index, a, b, x, y = map(int, take('BATCH_CLEAN'))
        require(index == i+1 and b-a == 5 and a > last and x == y == 0, 'Invalid cleanup proof')
        last = b
        if i == len(records):
            break
        r = records[i]
        index, n, hp, m, ehp, z, ez = map(int, take('BATCH_INIT'))
        require((index, n, hp, m, ehp) == (i+1, r['count'], r['hp']*r['count'],
                                           r['enemy_count'], r['enemy_hp']*r['enemy_count']),
                f'Unexpected starting strength at round {i+1}: {(n,hp,m,ehp)}')
        require((z > 0) == (r['kind'] == 'air') and (ez > 0) == (r['enemy_kind'] == 'air'),
                f'Unexpected spawn altitude at round {i+1}')
        index, t, a, h, b, eh, hit, ehit, loss, eloss = map(int, take('BATCH_END'))
        require(index == i+1 and 0 <= t <= 1250 and (not a or not b or t == 1250), 'Premature result')
        for alive, health, count, maximum, first, killed in [(a,h,n,hp,hit,loss),(b,eh,m,ehp,ehit,eloss)]:
            require(0 <= alive <= count and (alive > 0) == (health > 0) and 0 <= health <= maximum
                    and -1 <= first <= t and -1 <= killed <= t and (alive == count) == (killed == -1)
                    and (first != -1 or health == maximum), 'Invalid health or loss receipt')
        outcome = 'timeout' if a and b else 'won' if a else 'lost' if b else 'mutual'
        output.append(dict(round=i+1, ticks=t, survived=a, enemy_survived=b, hp=h, enemy_hp=eh,
                           first_hurt=hit, enemy_first_hurt=ehit, first_loss=loss, enemy_first_loss=eloss,
                           hp_pct=round(100*h/hp, 3), enemy_hp_pct=round(100*eh/ehp, 3), outcome=outcome))
    require(pos == len(lines), 'Extra arena events')
    return output


def parse_rooms(log, records, rooms):
    # Validate actual cleanup boundaries and wave membership before normalizing event order
    # for the shared per-round strength and outcome checks.
    lines = [s for s in log.splitlines() if s.startswith('BATCH_')]
    pos, last, normalized = 0, -1, []
    def take(kind):
        nonlocal pos
        require(pos < len(lines) and lines[pos].startswith(kind+' '), f'Missing {kind} at {pos}')
        s=lines[pos]; pos+=1
        return s
    for start in range(0, len(records), rooms):
        clean=take('BATCH_CLEAN')
        index,a,b,x,y=map(int,clean[12:].split(','))
        require(index==start+1 and b-a==5 and a>last and x==y==0, 'Invalid room cleanup')
        last=b
        width=min(rooms,len(records)-start)
        init={}; end={}
        for _ in range(2*width):
            require(pos < len(lines), 'Missing room event')
            line=lines[pos]; pos+=1
            kind,_,data=line.partition(' ')
            require(kind in ('BATCH_INIT','BATCH_END'), 'Unexpected room event')
            i=int(data.split(',')[0]); table=init if kind=='BATCH_INIT' else end
            require(start+1<=i<=start+width and i not in table and (kind!='BATCH_END' or i in init),
                    'Invalid room event index or order')
            table[i]=line
        require(len(init)==len(end)==width, 'Incomplete room wave')
        for i in range(start+1,start+width+1):
            normalized.extend([f'BATCH_CLEAN {i},{i*10},{i*10+5},0,0',init[i],end[i]])
    clean=take('BATCH_CLEAN')
    index,a,b,x,y=map(int,clean[12:].split(','))
    require(index==len(records)+1 and b-a==5 and a>last and x==y==0 and pos==len(lines), 'Invalid terminal room cleanup')
    normalized.append(f'BATCH_CLEAN {index},{index*10},{index*10+5},0,0')
    return parse_events('\n'.join(normalized),records)


_fingerprint = None
_stat = None


def runtime_stat():
    files = list((arena.DEV / 'mods' / 'cameo').rglob('*.yaml'))
    files += list(arena.DEV.glob('OpenRA*.dll'))
    files += [arena.DEV / 'OpenRA.exe', arena.DEV / 'mods' / 'cameo-dev' / 'mod.yaml']
    return tuple((str(p.relative_to(arena.DEV)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(files))


def checked_fingerprint():
    global _fingerprint, _stat
    current = runtime_stat()
    if _fingerprint is None:
        _fingerprint = arena.fingerprints(arena.DEV)
        _stat = current
    require(current == _stat, 'Private runtime changed')
    return _fingerprint


def run(args):
    started = datetime.now(timezone.utc).isoformat()
    clock = time.monotonic()
    p, checksum = read_plan(args.plan)
    require(0 <= args.batch < len(p['batches']), 'Invalid batch')
    b = p['batches'][args.batch]
    require(b['index'] == args.batch and len(b['records']) <= (144 if b.get('mixed') else 48), 'Invalid batch records')
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), 'Output must be new and outside checkout')
    require(0 < args.seed <= 2147483647, 'Invalid seed')
    factions = [ident(f) for f in b['factions']]
    cases = [fixture(r) for r in b['records']]
    rooms = getattr(args, 'rooms', 1) if b.get('room_safe', False) else 1
    require(rooms in (1,2,4), 'Invalid room count')
    before = checked_fingerprint()
    mapdir = out / 'variants' / arena.VARIANT
    arena.make_map(mapdir, factions, cases)
    (mapdir / 'test.lua').write_text(render(cases, rooms), encoding='utf-8')
    if b['terrain'] == 'water':
        water_map(mapdir / 'map.bin')
    map_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in mapdir.iterdir() if p.is_file()}
    setup = dict(plan_sha256=checksum, batch=args.batch, seed=args.seed, factions=factions,
                 rules_hash=before[0], dll_hash=before[1], fixtures_sha256=digest(cases), map_hashes=map_hashes,
                 rooms=rooms, started_utc=started)
    dump(out / 'setup.json', setup)
    dump(out / 'fixtures.json', cases)
    os.environ['CAMEO_DEV_SEED'] = str(args.seed)
    support = arena.runner.prepare_match_support(out, out / 'variants', arena.VARIANT, 1, 0, 1, 'trial')
    installed = support / arena.runner.USER_MAP_DIR / arena.VARIANT
    require(all(hashlib.sha256((installed/k).read_bytes()).hexdigest() == v for k,v in map_hashes.items()),
            'Installed map mismatch')
    launch = ['Game.Mod=cameo-dev', 'Sound.Device=none', 'Game.Platform=Null',
              f'Engine.EngineDir={arena.DEV}', f'Engine.ModSearchPaths={arena.DEV / "mods"}',
              f'Engine.SupportDir={support}', f'Launch.Map={arena.VARIANT}', 'Launch.Benchmark=duel-lab',
              'Graphics.VSync=False']
    code, output, status = arena.runner.run_match(arena.DEV / ('OpenRA.exe' if os.name == 'nt' else 'OpenRA'),
                                                  arena.DEV, launch, 7200 if b.get('mixed') else 1200)
    logs = support / 'Logs'
    require(code == 0 and status == 'ok' and not any(logs.glob('exception-*.log')), arena.runner.output_tail(output))
    require(before == checked_fingerprint(), 'Rules or DLLs changed during run')
    require(all(hashlib.sha256((installed/k).read_bytes()).hexdigest() == v for k,v in map_hashes.items()),
            'Installed map changed during run')
    dump(out / 'receipt.json', dict(status='ok', exit_code=code, support=str(support),
                                     ended_utc=datetime.now(timezone.utc).isoformat(),
                                     active_seconds=round(time.monotonic()-clock, 2),
                                     lua_sha256=hashlib.sha256((logs / 'lua.log').read_bytes()).hexdigest()))
    validate(args)


def series(args):
    p, checksum = read_plan(args.plan)
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), 'Series output must be new and outside checkout')
    require(args.seeds and len(set(args.seeds)) == len(args.seeds), 'Seeds must be distinct')
    stop = len(p['batches']) if args.stop is None else args.stop
    require(0 <= args.first < stop <= len(p['batches']), 'Invalid batch interval')
    out.mkdir(parents=True)
    summary = dict(plan_sha256=checksum, completed=[], failed=[])
    for batch in range(args.first, stop):
        for seed in args.seeds:
            if (out / 'STOP').exists():
                print('Stopped between games', flush=True)
                return
            leaf = out / f'batch-{batch:04d}-seed-{seed}'
            start = time.monotonic()
            try:
                run(SimpleNamespace(plan=args.plan, batch=batch, seed=seed, out=leaf, rooms=args.rooms))
                summary['completed'].append(dict(batch=batch, seed=seed, seconds=round(time.monotonic()-start, 1)))
            except (ValueError, OSError, KeyError, IndexError) as exc:
                summary['failed'].append(dict(batch=batch, seed=seed, error=str(exc)))
                print(f'FAILED batch={batch} seed={seed}: {exc}', flush=True)
            dump(out / 'series.json', summary)
    print(f'Series complete: {len(summary["completed"])} succeeded, {len(summary["failed"])} failed')


def validate(args):
    p, checksum = read_plan(args.plan)
    out = args.out.resolve() if hasattr(args, 'out') else args.run.resolve()
    setup, receipt = load(out / 'setup.json'), load(out / 'receipt.json')
    require(setup['plan_sha256'] == checksum, 'Wrong plan')
    b = p['batches'][setup['batch']]
    cases = [fixture(r) for r in b['records']]
    require(load(out / 'fixtures.json') == cases and digest(cases) == setup['fixtures_sha256'], 'Fixture mismatch')
    require(setup['factions'] == b['factions'] and setup['rules_hash'] and setup['dll_hash'], 'Invalid setup')
    mapdir = out / 'variants' / arena.VARIANT
    rooms=setup.get('rooms',1)
    require(rooms==1 or (rooms in (2,4) and b.get('room_safe',False)), 'Unsafe room setup')
    require((mapdir / 'test.lua').read_text(encoding='utf-8') == render(cases, rooms), 'Lua template changed')
    require(all(hashlib.sha256((mapdir/k).read_bytes()).hexdigest() == v for k,v in setup['map_hashes'].items()),
            'Map changed')
    require(receipt['status'] == 'ok' and receipt['exit_code'] == 0, 'Failed run')
    logs = Path(receipt['support']) / 'Logs'
    require(not any(logs.glob('exception-*.log')), 'Exception log found')
    require(hashlib.sha256((logs / 'lua.log').read_bytes()).hexdigest() == receipt['lua_sha256'], 'Lua log changed')
    seeds = set(re.findall(r'DEV SEED pinned - RandomSeed=(\d+)\b', (logs / 'server.log').read_text(encoding='utf-8-sig')))
    require(seeds == {str(setup['seed'])}, 'Seed mismatch')
    log=(logs / 'lua.log').read_text(encoding='utf-8-sig')
    rows = parse_events(log,b['records']) if rooms==1 else parse_rooms(log,b['records'],rooms)
    receipts = []
    for meta, row in zip(b['records'], rows):
        receipts.append(dict(meta, result=row, seed=setup['seed'], batch=setup['batch'],
                             rules_hash=setup['rules_hash'], dll_hash=setup['dll_hash']))
    dump(out / 'actor_receipts.json', receipts)
    print(f'Validated {len(receipts)} rounds in {out}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    q = sub.add_parser('plan')
    q.add_argument('--actors', type=Path, required=True)
    q.add_argument('--out', type=Path, required=True)
    q.add_argument('--ids', nargs='+')
    q.add_argument('--ids-file', type=Path)
    q.add_argument('--exclude-runs', type=Path, nargs='+')
    q.add_argument('--pairs', type=Path, help='Optional curated CSV: actor_id,opponent,role')
    q.add_argument('--budget', type=int, default=3000)
    q.add_argument('--roles', nargs='+', choices=['intended', 'counter', 'peer'], default=['intended', 'counter', 'peer'])
    q.add_argument('--no-controls', action='store_true')
    q = sub.add_parser('run')
    q.add_argument('--plan', type=Path, required=True)
    q.add_argument('--batch', type=int, required=True)
    q.add_argument('--seed', type=int, required=True)
    q.add_argument('--out', type=Path, required=True)
    q.add_argument('--rooms', type=int, choices=[1,2,4], default=1)
    q = sub.add_parser('validate')
    q.add_argument('--plan', type=Path, required=True)
    q.add_argument('--run', type=Path, required=True)
    q = sub.add_parser('series')
    q.add_argument('--plan', type=Path, required=True)
    q.add_argument('--out', type=Path, required=True)
    q.add_argument('--seeds', nargs='+', type=int, required=True)
    q.add_argument('--first', type=int, default=0)
    q.add_argument('--stop', type=int, help='Exclusive batch index')
    q.add_argument('--rooms', type=int, choices=[1,2,4], default=1)
    args = parser.parse_args()
    {'plan': plan, 'run': run, 'validate': validate, 'series': series}[args.command](args)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, IndexError) as exc:
        sys.exit(str(exc))
