"""Manual independent audit of completed game evidence. Never launches a game or writes the actor ledger."""
import argparse
import collections as co
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
when = datetime.now(timezone.utc)
read = lambda p: json.loads(p.read_bytes())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True,separators=(',',':')).encode()).hexdigest()
def under(p, child):
    if not p.resolve().is_relative_to(child.resolve()):
        raise ValueError('receipt refers to an external directory')
    return p
def true(value, reason):
    if not value: raise ValueError(reason)
def ts(x):return datetime.fromisoformat(x).timestamp()
def paths(base,name):
    # Skip runtime trees, generated maps and game logs. Do not follow junctions.
    avoid={'runtime','runtime-lean','dev-bin','variants','games','__pycache__','logs','mods','engine','bin','assets','support','binaries','maps','files','.git'}
    for folder,dirs,files in base.walk(follow_symlinks=False):
        dirs[:]=[s for s in dirs if s.lower() not in avoid and not s.lower().startswith(('dev-bin','runtime-')) and not (folder/s).is_junction()]
        if name in files: yield folder/name
def counts(seq):
    return dict(sorted(co.Counter(seq).items()))
def interval_union(spans):
    merged=[]
    for a,b in sorted(spans):
        if b<=a: continue
        if not merged or a>merged[-1][1]: merged.append([a,b])
        elif b>merged[-1][1]: merged[-1][1]=b
    return sum(b-a for a,b in merged)
def utc(n):return datetime.fromtimestamp(n,timezone.utc).isoformat(timespec='seconds')
def filesha(p):
    return sha(p) if p.is_file() else ''
def mark_error(errors,f,e):
    errors.append((str(f.relative_to(ROOT)), str(e)[:220]))
def equivalence(rules):
    equiv={'d9bca9e2fa09800d':('base','60346f3b0002576c'),'252764c66189166b':('candidate','bea1d2d0feb714a6')}
    if rules not in equiv:return rules
    arm,ref=equiv[rules]
    q=next(x for x in read(ROOT/'foreman/lean-comparison.json')['checks'] if x['arm']==arm)
    true(q['changed']==[] and q['data_sha256'][0]==q['data_sha256'][1] and q['dll_sha256'][0]==q['dll_sha256'][1],'unauthorized lean equivalence')
    return ref
def partial_info(folder):
    tag=folder.relative_to(ROOT).as_posix()
    if tag=='harness/wave2-primary-mixed/batch-0003-seed-876003':return (104,'td_nod_chemicalrocketsoldier','03')
    if tag=='harness/wave2-primary-mixed-continuation/batch-0007-seed-876007':return (112,'ra1_soviets_kotinnucleartank','07')
    return None
def partial_data(folder):
    limit,hazard,pack=partial_info(folder)
    receipt=read(folder/'receipt.json')
    hold=read(ROOT/('foreman/primary-'+pack+'-hold.json'))
    true(receipt['lua_sha256']==hold['logs'],'partial scope')
    if pack=='03':
        recroot=ROOT/'harness/wave2-primary-batch03-prefix-104'
        true(sha(recroot/'validation.json')=='48a0048ee137edfd2db01c8fcd41f58e153bb47714c960920b36f538af73544e' and sha(recroot/'prefix_actor_receipts.json')=='044d28d6fa7d978e484ae111ba0119ef20f1383e3430b9468fdd2d6bc2e22ed8','partial receipt drift')
        true(sha(folder/'setup.json')=='9ed1d5135f87eeff540d967d10e35ad91f4e2989abc4db9b18ce3d89fac6f02a' and sha(folder/'receipt.json')=='c593bc417217c58dc5c711f660203e79c1d924fcbbd2ead81f51a55e56832291','failed game identity')
        return read(recroot/'prefix_actor_receipts.json'),sha(recroot/'prefix_actor_receipts.json')
    # Ledger normalized from CSV, then checked against raw Lua, launch and packed plan.
    source=ROOT/'combat-coverage/native/w2-p-07-prefix/rounds.csv'
    true(sha(source)=='8257258ff3cbb0152223211871fff3ca4cf79a60fb9aca7e50c4e11da80388a7','original observations changed')
    true(sha(folder/'setup.json')=='3e20c588d7cdd2b8fb0a14bdfc475233b418705cb26492cbcd54ad49b098cb26' and sha(folder/'receipt.json')=='27680c78e4c57e2a4ce45b8c08710810ce12842683b98cd0d735ce3408edc7c2','partial seven provenance')
    result=[]
    with source.open(encoding='utf-8-sig',newline='') as fd:
        for a in csv.DictReader(fd):
            true(a['raw_sha256']==receipt['lua_sha256'] and a['setup_sha256']==hold['setup'] and a['receipt_sha256']==hold['receipt'] and a['revision']=='base','CSV source')
            item={key:a[key]for key in 'actor_id case category enemy_kind kind opponent prediction role rules_hash dll_hash'.split()}
            item.update({key:int(a[key])for key in 'cost count enemy_cost enemy_count gap opponent_cap orientation subject_cap seed batch'.split()})
            entry={key:int(a[key])for key in 'round ticks survived enemy_survived hp enemy_hp first_hurt enemy_first_hurt first_loss enemy_first_loss'.split()}
            entry.update(outcome=a['outcome'],hp_pct=float(a['hp_pct']),enemy_hp_pct=float(a['enemy_hp_pct']))
            item.update(hp=int(a['unit_hp']),enemy_hp=int(a['unit_enemy_hp']),spend_gap_pct=float(a['spend_gap_pct']),owner_factions=[a['owner'],a['opponent_owner']],result=entry)
            result.append(item)
    return result,sha(source)
def arena(folder,owner,roster,seen):
    setup=read(folder/'setup.json')
    receipt=read(folder/'receipt.json')
    portion=partial_info(folder)
    short=bool(portion)
    if short:
        limit,hazard,pack=portion
        records,_=partial_data(folder)
        true(len(records)==limit,'partial scope')
    else:
        if not (folder/'actor_receipts.json').is_file():
            driver=folder/'driver-receipt.json'
            if driver.exists(): raise ValueError(read(driver).get('reason','no valid per-round receipts'))
            raise ValueError('missing per-round receipts, no trial credit')
        records=read(folder/'actor_receipts.json')
    fixtures=read(folder/'fixtures.json')
    true(receipt.get('status')=='ok' and receipt.get('exit_code')==0,'unclean process exit')
    true(bool(records) and (144 if short else len(records))==len(fixtures),'round count mismatch')
    true(digest(fixtures)==setup['fixtures_sha256'],'inputs do not match hash')
    mdir=folder/'variants/cameo_unit_arena'
    true(bool(setup['map_hashes']) and all(filesha(under(mdir/file,mdir))==check for file,check in setup['map_hashes'].items()),'map hash mismatch')
    logs=under(Path(receipt['support'])/'Logs',folder)
    true(filesha(logs/'lua.log')==receipt['lua_sha256'],'Lua log mismatched')
    true(not list(logs.glob('exception*.log')),'exception log present')
    rng=set(re.findall(r'DEV SEED pinned - RandomSeed=(\d+)\b',(logs/'server.log').read_text('utf-8-sig')))
    true(rng=={str(setup['seed'])},'unconfirmed seed')
    script=(logs/'lua.log').read_text('utf-8-sig')
    true(not re.search(r'BATCH_FAIL|ARENA_UNCLEARED|POWER_FAIL',script),'script failure')
    if short:
        hazard_ids={r['actor_id'] for r in csv.DictReader((ROOT/'combat-coverage/hazards/combat-resources.csv').open(encoding='utf-8-sig'))}
        hazard_ids.update({'td_nod_apacheattackhelicopter','ra1_soviets_kotinnucleartank'})
        true(fixtures[limit][0]==hazard and hazard in hazard_ids and not any(f[0] in hazard_ids or f[2] in hazard_ids for f in fixtures[:limit]),'hazard earlier than prefix')
        true(re.findall(r'(?m)^BATCH_INIT (\d+),',script)==[str(v)for v in range(1,145)],'missing raw starts')
        true(re.findall(r'(?m)^BATCH_END (\d+),',script)==[str(v)for v in range(1,145)],'missing raw outcomes')
        true(re.findall(r'(?m)^OWNER_OK (\d+),',script)==[str(v)for v in range(1,145)],'owner event order')
        cutoff=script.index(f'OWNER_OK {limit+1},')
        true(script.index(f'BATCH_CLEAN {limit+1},')<cutoff<script.index(f'BATCH_INIT {limit+1},'),'unsafe cutoff')
        script=script[:cutoff]
        fixtures=fixtures[:limit]
    if owner=='defenses':
        true(len(re.findall(r'(?m)^POWER_OK ',script))==len(records),'missing per-round power proof')
    end_rounds={int(n): (int(t),int(leftcount),int(lhp),int(rightcount),int(rhp)) for n,t,leftcount,lhp,rightcount,rhp in re.findall(r'(?m)^BATCH_END (\d+),(\d+),(\d+),(\d+),(\d+),(\d+),',script)}
    true(len(end_rounds)==len(records),'incomplete raw results')
    true(len(re.findall(r'(?m)^BATCH_INIT ',script))==len(records),'incomplete spawn receipts')
    clean=[int(n) for n in re.findall(r'(?m)^BATCH_CLEAN (\d+),\d+,\d+,0,0\s*$',script)]
    true(clean==list(range(1,len(records)+2)),'missing cleanup before or after an encounter')
    starts={int(i):tuple(map(int,(n,h,m,g))) for i,n,h,m,g in re.findall(r'(?m)^BATCH_INIT (\d+),(\d+),(\d+),(\d+),(\d+),',script)}
    gameplay_rules=equivalence(setup['rules_hash'])
    emitted=[]; keys=set(); clash=set(); special=set(); excluded=[]; repeats=0; specimen={}
    factions=setup.get('factions',[])
    owners=co.defaultdict(set)
    for n,sub,vs in re.findall(r'(?m)^OWNER_OK (\d+),([a-z0-9_]+),([a-z0-9_]+)',script):
        owners[int(n)].add((sub,vs))
    matches=logs/'cameo-ai-matches.jsonl'
    seats=[json.loads(x)['player']['faction'] for x in matches.read_text('utf-8-sig').splitlines() if x.strip()] if matches.exists() else []
    map_text=(mdir/'map.yaml').read_text('utf-8-sig')
    if owners and len(owners)!=len(records):clash.add('missing per-round faction proof')
    if not owners:
        if len(factions)!=2 or not seats:clash.add('no observed subject faction')
        elif factions[0] not in seats:clash.add('unexpected subject faction '+'|'.join(seats))
        if 'LockFaction: True' not in map_text:clash.add('unlocked owner')
        ownerproof=re.findall(r'(?m)^(?:FACTIONS_OK|OWNER_OK|FACTION_OK|OWNERS_OK) ([a-z0-9_]+),([a-z0-9_]+)\s*$',script)
        if not ownerproof:clash.add('no Lua owner receipt')
        elif set(ownerproof)!={tuple(factions)}:clash.add('Lua faction mismatch')
    hazardfile=ROOT/'combat-coverage/hazards/product-terrain-paths.csv'
    hazards={'ra1_soviets_kotinnucleartank','td_nod_chemicalssmlauncher','td_nod_chemicalattackbike','td_nod_chemicalrocketsoldier','td_nod_chemicalstealthtank','td_nod_chemicalwarrior','td_nod_apacheattackhelicopter'}
    with hazardfile.open(encoding='utf-8-sig') as hf:hazards.update(q['actor_id'] for q in csv.DictReader(hf))
    firsthaz=next((j for j,row in enumerate(fixtures,1)if row[0] in hazards or row[2] in hazards),len(fixtures)+1)
    for i,(x,fix) in enumerate(zip(records,fixtures,strict=True),1):
        r=x['result'];n=r['round']
        true(n==i and n in end_rounds,'misordered receipt')
        true(starts.get(n)==(x['count'],x['hp']*x['count'],x['enemy_count'],x['enemy_hp']*x['enemy_count']),'round %d incorrect number or HP at spawn'%n)
        true((r['hp']>0)==(r['survived']>0) and (r['enemy_hp']>0)==(r['enemy_survived']>0),'inconsistent health with survivors')
        true(fix[:6]==[x[k] for k in ('actor_id','count','opponent','enemy_count','gap','orientation')],'input identities changed')
        true(end_rounds[n]==tuple(r[k] for k in ('ticks','survived','hp','enemy_survived','enemy_hp')),'result not bound to Lua')
        true(all(x[k]==setup[k] for k in ('dll_hash','rules_hash','seed','batch')),'identity mismatch')
        key=(digest(setup['map_hashes']),setup['seed'],gameplay_rules,setup['dll_hash'],n)
        true(key not in keys,'duplicate round identifier')
        if key in seen:
            true(seen[key]==end_rounds[n],'same seed and gameplay fingerprint, different result')
            repeats+=1
        keys.add(key);specimen[key]=end_rounds[n]
        want=tuple(factions)
        if owners:
            if len(fix)>=12 and all(isinstance(z,str) and z.startswith('Arena') for z in fix[8:10]):
                want=tuple(fix[10:12])
                true(len(want)==2 and fix[8]=='ArenaA_'+want[0] and fix[9]=='ArenaB_'+want[1],'mixed player identity')
                if 'owner_factions' in x:true(tuple(x['owner_factions'])==want,'actor owner metadata mismatch')
            elif len(fix)>=10 and tuple(fix[8:10])==tuple(factions):
                if 'LockFaction: True' not in map_text or not seats or factions[0] not in seats:clash.add('not locked to lobby faction')
            if owners.get(n)!={want}:clash.add('round faction evidence mismatch')
        if x['role']=='control': continue
        ident=x['actor_id'];sp=x['cost']*x['count'];esp=x['enemy_cost']*x['enemy_count']
        flags=set()
        if i>=firsthaz:flags.add('possible persistent terrain')
        for pos,(side,qty) in enumerate(((ident,x['count']),(x['opponent'],x['enemy_count']))):
            row=roster.get(side,{})
            cap=row.get('build_limit','')
            if cap.isdigit() and 0<int(cap)<qty:flags.add('cap')
            if row.get('factions') and len(want)>pos and want[pos] not in row['factions'].split('|'):flags.add('actor faction unavailable')
            if row.get('cost') and int(row['cost'])!=x['cost' if pos==0 else 'enemy_cost']:special.add('price override')
            if row.get('hp') and int(row['hp'])!=x['hp' if pos==0 else 'enemy_hp']:special.add('hp override')
        if min(sp,esp)<=0 or 100*abs(sp-esp)>5*min(sp,esp):flags.add('cost')
        if flags:excluded.append((n,ident,x['opponent'],sorted(flags)));continue
        emitted.append((ident,x['opponent'],x['role'],r['outcome'],x['gap'],x['orientation']))
    true(repeats in (0,len(records)),'partial duplicate run')
    seen.update(specimen)
    return emitted,len(records),sorted(clash),sorted(special),excluded,repeats
def terminal(path):
    if path.is_file():
        b=path.read_bytes()
        true(not re.search(rb'Fatal Lua Error|Uncaught CLR exception|Objective ID is out of range|stack traceback:|Script Error:|attempt to index a nil value',b,re.I),'fatal Lua marker, including post-success tail')
    else:raise ValueError('terminal log absent')
def main():
    app=argparse.ArgumentParser()
    app.add_argument('--since',default='2026-12-24T00:26:23+00:00')
    app.add_argument('--tag',required=True)
    opts=app.parse_args()
    assert re.fullmatch(r'[a-zA-Z0-9_.-]+',opts.tag)
    dst=ROOT/'foreman'/opts.tag
    t0=ts(opts.since);t1=when.timestamp()
    actors=ROOT/'combat-coverage/actors.csv'
    roster={a['actor_id']:a for a in csv.DictReader(actors.open(encoding='utf-8-sig'))}
    bounds=co.defaultdict(list);passed=co.defaultdict(list);errors=[];done=[];seen={};exposures=co.defaultdict(list)
    trials=[]
    probes=[]
    typed={}
    for valid in sorted([*(ROOT/'foreman').glob('mixed-verified-*/proof.json'),*(ROOT/'foreman').glob('mixed04-*/proof.json')]):
        vm=read(valid)
        typed[ROOT/'harness'/vm['folder']]=('combined formation',vm,valid)
    paid=ROOT/'foreman/paid-93138-verified.json'
    true(sha(paid)=='d181d82ac8f8c3e009ea1cd55a1991a53b4b6c6d5e5afed5d7137422aef281fb','paid review drift')
    vm=read(paid); typed[ROOT/vm['path']]=('paid progression',vm,paid)
    for addition in sorted((ROOT/'foreman'/'typed-reviews').glob('*.json')):
        item=read(addition);entry=under(ROOT/item['record'],ROOT/'foreman');true(sha(entry)==item['sha256'],'registered evidence drift')
        vm=read(entry);folder=under(ROOT/vm['path'],ROOT);true(folder not in typed and vm['cases']>0,'duplicate reference')
        typed[folder]=('reviewed scenario',vm,entry)
    power_ref=ROOT/'foreman/power-93136-verified.json'
    true(sha(power_ref)=='d4af6797712bc3e4cb84663a822df1a8bc239c3aa0dc7ade26bcd268d9fc91cb','defense live review drift')
    vm=read(power_ref)
    typed[ROOT/vm['path']]=('fixed power mechanics',vm,power_ref)
    captures=ROOT/'foreman/capture-verified-01.json'
    true(sha(captures)=='a3b2a97a73131cec20381ea122681e18ac2a08057eef081ca1e37f07d627fea9','capture audit changed')
    for job,vm in read(captures)['scenarios'].items():
        typed[ROOT/'defenses'/job]=('guarded and open paid capture',vm,captures)
    second=ROOT/'foreman/capture-verified-02.json'
    true(sha(second)=='5b316933adbba16fe614887c56e173d4949f071b3562a95954040d865dabc78e','second capture changed')
    for job,vm in read(second)['scenarios'].items():
        typed[ROOT/'defenses'/job]=('guarded and open paid capture',vm,second)
    direct=ROOT/'foreman/siege-93120-explicit.json'
    true(sha(direct)=='c27f257f001ec375b62e62d6a40a8e60c3ae93c5f0784db771e6cdcf95b4397b','siege drift')
    for row in read(direct)['arms']:
        leaf,sign={'powerplant':('direct-siege-powerplant-93120-r2','cf5e2e0a4eff454d6f6052cd8e1904e580eb81a820c4b8d8d6bc9ac8f090dc97'),'weaponsfactory':('direct-siege-weaponsfactory-93120','9effbaef4ae173502768121fe9e60276de49dbef0e93f1a6a98f06540fc9292d')}[row['case']]
        typed[ROOT/'defenses'/leaf]=('single fixed objective',dict(row,receipt=sign,cases=len(row['events'])),direct)
    dproof=ROOT/'foreman/siege-screen-93121-verified.json'
    true(sha(dproof)=='43790f456231717a10d8e72c0487520f4245ddeeaeb936c3a292b9d7a8410771','screen setup proof drift')
    rm=read(dproof)
    typed[ROOT/rm['path']]=('direct screened objective',dict(log=rm['raw'],receipt=rm['inputs'],setup=rm['setup'],cases=len(rm['results']),ar=rm['actors']),dproof)
    delivery=ROOT/'foreman/escort-delivery-verified-01.json'
    true(sha(delivery)=='6f5ded06efa5973dc1b105756a677f2c78d933ae0e58e478ad6f1a02ef2d458e','delivery proof drift')
    old_passive=None
    for title,row in read(delivery)['sources'].items():
        if title=='delivery':
            old_passive=ROOT/row['path']
            continue
        typed[ROOT/row['path']]=('stationary control',row,delivery)
    bp=ROOT/'foreman/bfg-gate-four-controls.json'
    if bp.exists():
        true(sha(bp)=='0bc7981d40b28b9acec3bb0571c033aa6bde4eec13ec5fa7410d32aee6a42e6d','gate test drift')
        for row in read(bp)['results'].values():
            typed[ROOT/row['path']]=('BFG availability',row,bp)
    for owner in ('harness','defenses'):
        for f in sorted(paths(ROOT/owner,'setup.json'),key=lambda v: (v.stat().st_mtime,v.as_posix())):
            d=f.parent;receipt=d/'receipt.json'
            if not receipt.is_file():
                if d.name=='fixed-power-run-93134-r2':
                    exc=d/'games'
                    hits=list(exc.rglob('exception-2026-12-24T063420Z.log'))
                    true(len(hits)==1 and sha(f).startswith('0fc4029be84c'),'power stimulus process mismatch')
                    log=hits[0].read_text(encoding='utf-8-sig',errors='replace')
                    true('invalid Target'in log and 'AttackBomber.'in log,'aircraft probe failure changed')
                    a=max(t0,ts(read(f)['started_utc']));b=min(t1,ts('2026-12-24T06:34:20+00:00'))
                    if b>a:bounds[owner].append((a,b));mark_error(errors,d,'No bomb destination. Held as failed, no unique defense verdicts.')
                    continue
                if (d/'bfg-gate-driver-receipt.json').exists():
                    drv=read(d/'bfg-gate-driver-receipt.json')
                    if drv.get('started_utc') and drv.get('ended_utc'):
                        a=max(t0,ts(drv['started_utc']));b=min(t1,ts(drv['ended_utc']))
                        if b>a:bounds[owner].append((a,b));mark_error(errors,d,'BFG preflight or boot failure')
                    continue
                if d==ROOT/'harness/wave2-primary-mixed-continuation/batch-0009-seed-876009':
                    q=read(ROOT/'foreman/harkonnen-crash-02.json')
                    true(sha(f)==q['snapshot'] and sha(ROOT/q['path'])==q['exception_hash'],'crash evidence changed')
                    start=max(t0,ts(q['start_utc']));end=min(t1,ts(q['end_lower_bound_utc']))
                    if end>start:
                        bounds[owner].append((start,end))
                        mark_error(errors,d,'game crash, missing Harkonnen die1. zero accepted rounds')
                continue
            try:
                setup=read(f);rec=read(receipt)
                if 'fixtures_sha256' not in setup:continue
                b=ts(rec['ended_utc']) if rec.get('ended_utc') else receipt.stat().st_mtime
                a=ts(setup['started_utc']) if setup.get('started_utc') else f.stat().st_mtime
                if (d/'driver-receipt.json').exists():
                    dr=read(d/'driver-receipt.json')
                    if dr.get('start_utc') and dr.get('end_utc'):a=ts(dr['start_utc']);b=ts(dr['end_utc'])
                if b<t0:continue
                a=max(a,t0);b=min(b,t1)
                bounds[owner].append((a,b))
                if rec.get('support'):terminal(under(Path(rec['support']),d)/'Logs/lua.log')
                if d in typed:
                    t,q,ref=typed[d];support=under(Path(rec['support']),d)
                    true(sha(receipt)==q.get('receipt',q.get('driver')) and rec['status']=='ok' and rec['exit_code']==0,'typed process')
                    true(sha(support/'Logs/lua.log')==rec['lua_sha256']==q['log'],'typed log')
                    true(not list((support/'Logs').glob('exception*.log')),'typed exception')
                    if t=='combined formation':true(all(sha(ref.parent/k)==v for k,v in q['outputs'].items()),'typed table drift')
                    elif t=='direct screened objective':true(sha(f)==q['setup'] and sha(d/'actor_receipts.json')==q['ar'],'screen attribution drift')
                    elif t=='stationary control':true(sha(f)==q['setup'] and setup['plan_sha256']==q['plan'] and q['cleanup']==q['cases']+1,'passive plan drift')
                    elif t in ['paid progression','reviewed scenario']:
                        true(sha(f)==q['setup'] and setup['plan_sha256']==q['plan'] and sha(next((d/'variants').glob('*/test.lua')))==q['script'],'scenario inputs')
                        if t=='paid progression':true(sha(d/'progression-paid-evidence.json')==q['typed'] and len(q['measurements'])==6 and q['cases']==3,'paid release data')
                        else:true(q['bindings'] and all(sha(under(ROOT/k,ROOT))==v for k,v in q['bindings'].items()),'drift in registered scenario')
                    elif t=='fixed power mechanics':
                        true(sha(f)==q['setup'] and setup['plan_sha256']==q['plan'] and q['cases']==len(q['measurements'])==10,'fixed power plan')
                        true(sha(d/'fixed-power-evidence.json')==q['typed'] and sha(next((d/'variants').glob('*/test.lua')))==q['script'],'fixed power evidence')
                    elif t=='guarded and open paid capture':
                        true(sha(f)==q['setup'] and setup['plan_sha256']==q['plan_digest'] and len(q['measurements'])==q['cases'],'capture inputs')
                        true(sha(next(d.glob('*-evidence.json')))==q['evidence'] and sha(next((d/'variants').glob('*/test.lua')))==q['script'],'capture source')
                    elif t=='single fixed objective':true(sha(f)==q['setup'] and sha(d/'driver-receipt.json')==q['driver'],'siege setup')
                    else:true(sha(f)==q['inputs'] and sha(d/'bfg-gate-driver-receipt.json')==q['driver'],'BFG inputs drifted')
                    probes.append(dict(probe=t,path=str(d.relative_to(ROOT)),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),success=True,cases=q.get('cases',1),sha256=sha(ref),credit='verified separately, not ordinary trial or game'))
                    passed[owner].append((a,b))
                    continue
                if d.name.startswith('fixed-power-run-'):
                    raise ValueError('Incomplete or pending dedicated fixed-power log review. No new defense decision.')
                if d==old_passive:
                    raise ValueError('HoldFire plus AttackMove returned fire. All 28 intended passive controls disqualified. Original entire run charged as held. See escort-delivery-verified-01.')
                if d.name=='td02-protected-flat-93107':
                    raise ValueError('DEV loaded baseline instead of flat overlay, superseded by native root')
                if d.name.startswith('td02-protected-'):
                    info=read(d/'td02-overlay-evidence.json')
                    true(info.get('engine_dir') and Path(info['engine_dir'])/'mods'==Path(info['mod_search_path']),'unproven DEV root')
                    true(info['arm']in ('flat','pct') and info['rules_hash']==setup['rules_hash']==read(ROOT/'foreman/td02-native-probes.json')['arms'][info['arm']]['trial'],'unexpected protected arm')
                    true(all(sha(Path(info['engine_dir'])/k)==v for k,v in info['overlay_files'].items()),'protected drift')
                    output=under(Path(rec['support']),d)/'Logs/lua.log'
                    impacts=re.findall(r'(?m)^ASSET_HIT [1-4],\d+,td_nod_minigunner,(\d+)$',output.read_text('utf-8-sig'))
                    true(impacts==[('748' if info['arm']=='flat' else '2245')]*4,'Wood first-hit receipts')
                    true(sha(output)!=sha(under(Path(read(ROOT/'defenses/native-gdi-protected-direct-attack-93107/receipt.json')['support']),ROOT/'defenses/native-gdi-protected-direct-attack-93107')/'Logs/lua.log'),'no actual log change')
                if d.name.startswith('bfg-'):
                    raise ValueError('invalid stimulus or unverified BFG preplacement')
                if owner=='harness' and d.name.startswith('combined-'):
                    log=under(Path(rec['support']),d)/'Logs/lua.log'
                    raise ValueError('combined script failure' if 'Fatal Lua' in log.read_text('utf-8-sig') else 'combined pending independent evidence')
                results,total,caveats,overrides,excl,repeats=arena(d,owner,roster,seen)
                phase='diagnostic' if ('pilot' in d.relative_to(ROOT).as_posix() or caveats) else 'role trial'
                if owner=='defenses' and not caveats:phase='powered proof'
                if d.name=='corrino-extended-01-candidate-seed-880201':
                    phase='diagnostic';caveats=list(caveats)+['old 1250 cap, replaced by actual 2000 pack']
                if repeats:phase='repeat control';results=[]
                held=0
                if partial_info(d):
                    true(not caveats and total==partial_info(d)[0] and not repeats and not excl and not overrides,'invalid prefix')
                    phase='role trial (prefix only)';held=144-total
                done.append(dict(held_rounds=held,excluded=excl,overrides=overrides,repeat_rounds=repeats,owner=owner,phase=phase,path=str(d.relative_to(ROOT)),rounds=total,noncontrol=len(results),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),flags=caveats))
                for record in results:
                    trials.append((owner,phase,str(d.relative_to(ROOT)),*record))
                    if phase!='diagnostic':exposures[(owner,record[0])].append(record[1:])
                passed[owner].append((a,b))
            except (OSError,ValueError,KeyError,TypeError) as e:
                mark_error(errors,d,e)
    match_holds=read(ROOT/'foreman/match-holds-03.json')
    match_ids=set();matches=[];factions=set();arsenal=[];full_factions=set()
    h14=ROOT/'combat-coverage/harkonnen-death-01/after-runtime-run-20261224T0210Z/proof.json'
    fv=ROOT/'foreman/fusion-verified-01.json'
    true(sha(fv)=='57d7b807c49c1b9d774cf8b7e051d82d0de5cf21a7df16aaf20b317088d769de','Fusion proof drift')
    fusion={m['source']:m for m in read(fv)['scenarios']}
    manual=[h14,*(ROOT/'economy').glob('fusion01-nonbot-queue-probe-*/fusion-?-proof.json')]
    for f in sorted([*paths(ROOT/'economy','proof.json'),*manual]):
        d=f.parent;owner='economy'
        try:
            q=read(f);b=f.stat().st_mtime
            if f==h14:
                expected=read(ROOT/'foreman/harkonnen01-game-proof.json')
                true(sha(f)==expected['run_sha256'] and q['candidate_file_sha256']==expected['actor'] and q['variant_sha256']==q['source_variant_sha256']==expected['map_match'],'Harkonnen variant mismatch')
                q['runtime_sha256']=q['common_dll_sha256'];q['factions']=['atreides','harkonnen']
            if b<t0:continue
            secs=float(q.get('elapsed',q.get('elapsed_seconds',0)))
            true(secs>0,'no elapsed time in receipt')
            if q.get('started_utc'):b=ts(q['started_utc'])+secs
            a=max(t0,b-secs);b=min(b,t1);bounds[owner].append((a,b))
            for lua in d.glob('games/**/Logs/lua.log'):terminal(lua)
            if d.name.startswith(('palace-airstrike-','palace-probe-')):
                check=ROOT/'foreman/palace-live-03.json'
                good=read(check)
                true(sha(check)=='376af6362d58334ac91bd0027bc70f342c67b3358f036b312edefd9eac0ffe94' and sha(f)==good['proof'],'Palace diagnostic or other unverified fixture')
                logs=under(Path(q['logs']),d)
                true(q['status']=='ok' and q['exit_code']==0 and not q['exceptions'] and sha(logs/'lua.log')==good['log'] and not list(logs.glob('exception*.log')),'Palace proof changed')
                probes.append(dict(probe='Palace production, strike, intercept',path=str(d.relative_to(ROOT)),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),success=True,cases=3,sha256=sha(check),credit='One guided scenario. Natural charge and final cost not established.'))
                passed[owner].append((a,b))
                continue
            if d.name.startswith('fusion01-nonbot-queue-probe-'):
                logs=under(Path(q['logs']),d)
                true(sha(f) in fusion and q['status']=='ok' and q['exit_code']==0 and not list(logs.glob('exception*.log')),'Fusion diagnostic or unverified')
                vs=fusion[sha(f)]
                true(q['guarded_script_sha256']==vs['arm'] and sha(logs/'lua.log')==vs['log'],'Fusion Lua drift')
                probes.append(dict(probe='Fusion paid conversion',path=str(d.relative_to(ROOT)),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),success=True,cases=1,sha256=sha(fv),credit='Power and queue evidence only'))
                passed[owner].append((a,b))
                continue
            if d.name.startswith(('op2-crate-','replay-18-op2-','ornistrike-')):
                logs=under(Path(q['logs']),d)
                true(q.get('status')=='ok' and q.get('exit_code')==0 and not list(logs.glob('exception*.log')),'nonstandard controlled fixture or replay failed')
                true('Fatal Lua Error' not in (logs/'lua.log').read_text('utf-8-sig'),'controlled script failure')
                probes.append(dict(probe='separate experimental run',path=str(d.relative_to(ROOT)),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),success=None,sha256=sha(f),credit='zero pending separate validation'))
                continue
            if d.name.startswith('armymen-no-bot-order-'):
                logs=under(Path(q['logs']),d)
                true(q['status']=='ok'and q['exit_code']==0 and not q['exceptions'] and not list(logs.glob('exception*.log')),'Army order fixture process failed')
                lines=(logs/'lua.log').read_text('utf-8-sig')
                true('Fatal Lua Error'not in lines,'Army order fixture Lua failed')
                true(re.search(r'players sideA=Multi0 [^\n]*bot=false cash=(\d+) sideBbot=false',lines),'unverified player')
                outcome=re.findall(r'(?m)^\[ARMY-PROBE\] result success=(true|false) reason=([^\s]+) tick=(\d+) cash=(\d+)',lines)
                true(len(outcome)==1,'no terminal Army proof')
                ok,reason,tick,cash=outcome[0]
                if ok=='true':
                    true('bazooka-produced=true type=army_bazooka' in lines and 'hq-transformed'in lines,'incomplete training outcome')
                probes.append(dict(probe='controlled Army orders',path=str(d.relative_to(ROOT)),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),success=ok=='true',reason=reason,tick=int(tick),cash=int(cash),sha256=sha(logs/'lua.log'),credit='diagnostic only, not a full match'))
                passed[owner].append((a,b));continue
            if d.name.startswith('death-siblings-probe-'):
                if d.name.endswith('0220Z'):raise ValueError('invalid typed fixture, no kills issued')
                if d.name.endswith('0223Z'):raise ValueError('typed probe did not terminate, later Palace airstrike crash')
                record=read(ROOT/'foreman/death-siblings02-game-proof.json')
                true(sha(f)==record['source'] and q['status']=='ok' and q['exit_code']==0 and q['result_marker_found'] and not q['exceptions'],'invalid death proof')
                logs=under(Path(q['logs']),d)
                true(not list(logs.glob('exception*.log'))and sha(logs/'lua.log')==record['log'],'typed death log drift')
                probes.append(dict(probe='typed deaths',path=str(d.relative_to(ROOT)),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),actors=sorted(record['targets']),credit='technical only'))
                passed[owner].append((a,b));continue
            true(q['status']=='ok' and q['exit_code']==0 and q.get('valid',True) and not q['exceptions'],'missing success proof')
            logs=under(Path(q['logs']) if q.get('logs') else Path(q['match_log']).parent,d)
            true(not list(logs.glob('exception*.log')),'exception present')
            true('Null platform: headless' in (logs/'graphics.log').read_text('utf-8-sig'),'missing Null renderer')
            debug=(logs/'debug.log').read_text('utf-8-sig')
            true('[CAMEO-DEV] Dev assembly loaded' in debug,'missing DEV assembly')
            rows=[json.loads(s) for s in (logs/'cameo-ai-matches.jsonl').read_text('utf-8-sig').splitlines() if s.strip()]
            true(len(rows)==2 and rows[0]['game_uid']==rows[1]['game_uid'],'unexpected match data')
            uid=rows[0]['game_uid']
            true(uid not in match_ids,'duplicate full match')
            sides=[x['player']['faction'] for x in rows]
            true(co.Counter(sides)==co.Counter(q['factions'] if 'factions' in q else [q['faction'],q['opponent']]),'unexpected match factions')
            if f==h14:true(uid==expected['game_uid'] and sha(logs/'cameo-ai-matches.jsonl')==expected['match_sha256'],'match drift')
            outcomes=[x['player']['outcome'] for x in rows]
            nature='decisive' if sorted(outcomes)==['lost','won'] else 'partial'
            if 'start' in str(d.relative_to(ROOT)).lower() or q.get('cutoff') or q.get('synthetic_end'):nature='start'
            if 'probe' in str(d.relative_to(ROOT)).lower():nature='probe'
            if 'explorer-probe' in str(d):
                console=(d/'console.log').read_text('utf-8-sig',errors='replace')
                true('EXPLORER_PROBE outpost observed tick=2257' in console and 'deployed=true' in console,'no Explorer deployment')
            tics=rows[0]['duration_ticks']
            true(tics>0 and tics==rows[1]['duration_ticks'],'different durations for same game')
            flags=[]
            channels={x[0]:[int(z) for z in x[1:]] for x in re.findall(r'\[LOG-IO-CHANNEL\] writer=(\S+) produced=(\d+) accepted=(\d+) written=(\d+) failed=(\d+) dropped=(\d+)',debug)}
            for name in ('AiMatchLogWriterDev','economy-health','unit-queue'):
                chan=channels.get(name)
                if not chan or chan[0]!=chan[1] or chan[0]!=chan[2] or chan[3:]!=[0,0]:flags.append('unconfirmed channel '+name)
            if not re.search(r'\[LOG-IO-EVIDENCE\] complete=true .*final=1',debug): flags.append('no final global telemetry guarantee')
            health=logs/'cameo-ai-economy-health.jsonl'
            if health.exists():
                ends=[json.loads(s) for s in health.read_text('utf-8-sig').splitlines() if '"complete":true' in s]
                if not ({r['player'] for r in ends if r.get('game_uid')==uid and r.get('dropped')==0}>={'Multi0','Multi1'}):flags.append('unconfirmed economy end')
            else:flags.append('no economy health')
            factions.update(sides);match_ids.add(uid)
            if nature=='decisive' and any(row['stats']['resources_spent']==0 for row in rows):
                nature='zero-spend'
                flags.append('one or more sides spent nothing, exclude balance inference')
            if nature=='decisive' and uid in match_holds:
                hold=match_holds[uid]
                true(sha(logs/'cameo-ai-matches.jsonl')==hold['match_sha256'] and sha(f)==hold['proof_sha256'],'held game changed')
                nature='economic-review'
                flags.append(hold['reason'])
            if nature=='decisive':
                full_factions.update(sides)
                for row in rows:
                    for item in row['arsenal']:
                        if item['created']>0:
                            ident=item['type'].lower()
                            arsenal.append([uid,row['player']['faction'],ident,roster.get(ident,{}).get('class','nonqueue'),item['created'],item['lost'],item['killed_value'],row['player']['outcome']])
            matches.append(dict(path=str(d.relative_to(ROOT)),uid=uid,teams=sides,outcomes=outcomes,ticks=tics,classification=nature,spent=[x['stats']['resources_spent'] for x in rows],seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),limits=flags,map=rows[0]['map_title'],match_sha256=sha(logs/'cameo-ai-matches.jsonl'),runtime=q.get('runtime_sha256')))
            passed[owner].append((a,b))
        except (OSError,ValueError,KeyError,TypeError) as e:mark_error(errors,f,e)
    rates={k:{'observed_seconds':round(interval_union(bounds[k]),1),'verified_input_seconds':round(interval_union(passed[k]),1),'rejected_or_unverified_seconds':round(interval_union(bounds[k])-interval_union(passed[k]),1),'observed_slot_pct':round(interval_union(bounds[k])*100/(t1-t0),1)} for k in ('harness','defenses','economy')}
    ids=sorted(k[1] for k in exposures if k[0]=='harness' and roster.get(k[1],{}).get('class')=='combat')
    both=[s for s in ids if {'intended','counter'}<={item[1] for item in exposures['harness',s]}]
    data={'since':utc(t0),'until':utc(t1),'elapsed_hours':round((t1-t0)/3600,4),'roster_sha256':sha(actors),'classes':counts(r['class'] for r in roster.values()),'verified_trials':len(done),'verified_rounds':sum(x['rounds']-x['repeat_rounds'] for x in done),'distinct_nonpilot_subjects':len(ids),'with_both_types':len(both),'powered_defense_subjects':sum(1 for k in exposures if k[0]=='defenses'),'economic_games':len(matches),'economic_games_by_kind':counts(d['classification'] for d in matches),'factions_seen':len(factions),'full_factions':sorted(full_factions),'full_match_distinct_by_class':counts(cl for aid,cl in set((row[2],row[3]) for row in arsenal)),'observed_driver_lower_bounds':rates,'rejected_or_needing_review':errors}
    data['special_probes']=probes
    data['rounds_by_kind']={k:sum(v['rounds'] for v in done if v['phase']==k) for k in set(x['phase'] for x in done)}
    data['slot_seconds']={'capacity':round(3*(t1-t0),1),'finished_run_occupancy':round(sum(r['observed_seconds'] for r in rates.values()),1),'rejected_or_unverified':round(sum(r['rejected_or_unverified_seconds'] for r in rates.values()),1),'zero_spend':round(sum(x['seconds'] for x in matches if x['classification']=='zero-spend'),1),'economic_review':round(sum(x['seconds'] for x in matches if x['classification']=='economic-review'),1),'arena_owner_gap':round(sum(x['seconds'] for x in done if any('faction' in fl or 'owner' in fl for fl in x['flags'])),1)}
    data['withheld_partial_rounds']=sum(v['held_rounds'] for v in done)
    data['eligible_comparisons']=sum(v['noncontrol'] for v in done if v['phase'] not in ('diagnostic','repeat control'))
    droids={'futuretech_cannondroid','futuretech_scoutdroid','futuretech_shotgundroid','futuretech_missiledroid'}
    disabled=[t for t in trials if t[1] not in ('diagnostic','repeat control') and (t[3] in droids or t[4] in droids) and not 'powered-droid' in t[2]]
    data['unpowered_droid_comparisons']=len(disabled)
    data['eligible_comparisons']-=len(disabled)
    data['excluded_comparisons']=len(disabled)+sum(len(v['excluded']) for v in done if v['phase'] not in ('diagnostic','repeat control'))
    dst.mkdir(parents=True,exist_ok=False)
    out=dict(range=[t0,t1],owners={k:dict(complete=bounds[k],verified=passed[k]) for k in rates},terminal='check through EOF even after scripted completion')
    (dst/'spans.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    for name,items in [('summary',data),('trials',done),('games',matches)]:
        (dst/(name+'.json')).write_text(json.dumps(items,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with (dst/'seen.csv').open('w',encoding='utf-8',newline='') as fh:
        out=csv.writer(fh);out.writerow(['source','purpose','path','subject','opponent','role','result','gap','direction']);out.writerows(trials)
    with (dst/'match_appearances.csv').open('w',encoding='utf-8',newline='') as fh:
        out=csv.writer(fh);out.writerow(['game_uid','faction','actor','class','created','lost','killed_value','result']);out.writerows(arsenal)
    print(json.dumps(data,ensure_ascii=False))
if __name__=='__main__': main()
