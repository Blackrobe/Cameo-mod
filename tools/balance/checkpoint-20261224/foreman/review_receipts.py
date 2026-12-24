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
def arena(folder,owner,roster,seen):
    setup=read(folder/'setup.json')
    receipt=read(folder/'receipt.json')
    records=read(folder/'actor_receipts.json')
    fixtures=read(folder/'fixtures.json')
    true(receipt.get('status')=='ok' and receipt.get('exit_code')==0,'unclean process exit')
    true(bool(records) and len(records)==len(fixtures),'round count mismatch')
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
    if owner=='defenses':
        true(len(re.findall(r'(?m)^POWER_OK ',script))==len(records),'missing per-round power proof')
    end_rounds={int(n): (int(t),int(leftcount),int(lhp),int(rightcount),int(rhp)) for n,t,leftcount,lhp,rightcount,rhp in re.findall(r'(?m)^BATCH_END (\d+),(\d+),(\d+),(\d+),(\d+),(\d+),',script)}
    true(len(end_rounds)==len(records),'incomplete raw results')
    true(len(re.findall(r'(?m)^BATCH_INIT ',script))==len(records),'incomplete spawn receipts')
    true(bool(re.findall(r'(?m)^BATCH_CLEAN \d+,\d+,\d+,0,0\s*$',script)),'missing cleanup')
    emitted=[]; keys=set(); clash=set()
    for i,(x,fix) in enumerate(zip(records,fixtures,strict=True),1):
        r=x['result'];n=r['round']
        true(n==i and n in end_rounds,'misordered receipt')
        true(fix[:6]==[x[k] for k in ('actor_id','count','opponent','enemy_count','gap','orientation')],'input identities changed')
        true(end_rounds[n]==tuple(r[k] for k in ('ticks','survived','hp','enemy_survived','enemy_hp')),'result not bound to Lua')
        true(all(x[k]==setup[k] for k in ('dll_hash','rules_hash','seed','batch')),'identity mismatch')
        key=(setup['map_hashes'].get('test.lua'),setup['seed'],setup['rules_hash'],setup['dll_hash'],setup['map_hashes'].get('map.yaml'),n)
        true(key not in seen and key not in keys,'identical map, seed and round already counted')
        keys.add(key)
        if x['role']=='control': continue
        ident=x['actor_id'];sp=x['cost']*x['count'];esp=x['enemy_cost']*x['enemy_count']
        if owner=='harness':
            for side,qty in ((ident,x['count']),(x['opponent'],x['enemy_count'])):
                cap=roster.get(side,{}).get('build_limit','')
                if cap.isdigit() and 0<int(cap)<qty:clash.add('cap')
            if 100*abs(sp-esp)>5*min(sp,esp):clash.add('cost')
        emitted.append((ident,x['opponent'],x['role'],r['outcome'],x['gap'],x['orientation']))
    seen.update(keys)
    return emitted,len(records),sorted(clash)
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
    bounds=co.defaultdict(list);passed=co.defaultdict(list);errors=[];done=[];seen=set();exposures=co.defaultdict(list)
    trials=[]
    for owner in ('harness','defenses'):
        for f in sorted(paths(ROOT/owner,'setup.json')):
            d=f.parent;receipt=d/'receipt.json'
            if not receipt.is_file():continue
            try:
                setup=read(f);rec=read(receipt)
                if 'fixtures_sha256' not in setup:continue
                b=ts(rec['ended_utc']) if rec.get('ended_utc') else receipt.stat().st_mtime
                a=ts(setup['started_utc']) if setup.get('started_utc') else f.stat().st_mtime
                if b<t0:continue
                a=max(a,t0);b=min(b,t1)
                bounds[owner].append((a,b))
                results,total,caveats=arena(d,owner,roster,seen)
                phase='diagnostic' if ('pilot' in d.relative_to(ROOT).as_posix() or caveats) else 'role trial'
                if owner=='defenses' and not caveats:phase='powered proof'
                done.append(dict(owner=owner,phase=phase,path=str(d.relative_to(ROOT)),rounds=total,noncontrol=len(results),seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b),flags=caveats))
                for record in results:
                    trials.append((owner,phase,str(d.relative_to(ROOT)),*record))
                    if phase!='diagnostic':exposures[(owner,record[0])].append(record[1:])
                passed[owner].append((a,b))
            except (OSError,ValueError,KeyError,TypeError) as e:
                mark_error(errors,d,e)
    match_ids=set();matches=[];factions=set()
    for f in sorted(paths(ROOT/'economy','proof.json')):
        d=f.parent;owner='economy'
        try:
            q=read(f);b=f.stat().st_mtime
            if b<t0:continue
            a=max(t0,b-float(q['elapsed']));b=min(b,t1);bounds[owner].append((a,b))
            true(q['status']=='ok' and q['exit_code']==0 and q['null'] and q['dev_loaded'] and not q['exceptions'],'missing success proof')
            rows=[json.loads(s) for s in under(Path(q['match_log']),d).read_text('utf-8-sig').splitlines() if s.strip()]
            true(len(rows)==2 and rows[0]['game_uid']==rows[1]['game_uid'],'unexpected match data')
            true(rows[0]['game_uid'] not in match_ids,'duplicate full match')
            match_ids.add(rows[0]['game_uid'])
            sides=[x['player']['faction'] for x in rows]
            true(co.Counter(sides)==co.Counter(q['factions']),'unexpected match factions')
            outcomes=[x['player']['outcome'] for x in rows]
            nature='decisive' if sorted(outcomes)==['lost','won'] else 'partial'
            if 'start' in str(d.relative_to(ROOT)).lower() or q.get('cutoff'):nature='start'
            factions.update(sides)
            matches.append(dict(path=str(d.relative_to(ROOT)),teams=sides,outcomes=outcomes,ticks=rows[0]['duration_ticks'],classification=nature,spent=[x['stats']['resources_spent'] for x in rows],seconds=round(b-a,1),start_utc=utc(a),end_utc=utc(b)))
            passed[owner].append((a,b))
        except (OSError,ValueError,KeyError,TypeError) as e:mark_error(errors,f,e)
    rates={k:{'observed_seconds':round(interval_union(bounds[k]),1),'verified_input_seconds':round(interval_union(passed[k]),1),'observed_slot_pct':round(interval_union(bounds[k])*100/(t1-t0),1)} for k in ('harness','defenses','economy')}
    ids=sorted(k[1] for k in exposures if k[0]=='harness' and roster.get(k[1],{}).get('class')=='combat')
    both=[s for s in ids if {'intended','counter'}<={item[1] for item in exposures['harness',s]}]
    data={'since':utc(t0),'until':utc(t1),'elapsed_hours':round((t1-t0)/3600,4),'roster_sha256':sha(actors),'classes':counts(r['class'] for r in roster.values()),'verified_trials':len(done),'verified_rounds':sum(x['rounds'] for x in done),'distinct_nonpilot_subjects':len(ids),'with_both_types':len(both),'powered_defense_subjects':sum(1 for k in exposures if k[0]=='defenses'),'economic_games':len(matches),'economic_games_by_kind':counts(d['classification'] for d in matches),'factions_seen':len(factions),'observed_driver_lower_bounds':rates,'rejected_or_needing_review':errors}
    dst.mkdir(parents=True,exist_ok=False)
    for name,items in [('summary',data),('trials',done),('games',matches)]:
        (dst/(name+'.json')).write_text(json.dumps(items,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with (dst/'seen.csv').open('w',encoding='utf-8',newline='') as fh:
        out=csv.writer(fh);out.writerow(['source','purpose','path','subject','opponent','role','result','gap','direction']);out.writerows(trials)
    print(json.dumps(data,ensure_ascii=False))
if __name__=='__main__': main()
