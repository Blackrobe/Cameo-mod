"""Independent review of the frozen first set of role decisions. Does not declare characters balanced."""
from pathlib import Path
import csv,json,hashlib,collections as co,sys
from datetime import datetime,timezone
ev=Path(__file__).resolve().parents[1]
h=ev.parent
dp=ev/'combat-coverage'
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as fd:return list(csv.DictReader(fd))
def read(f):return json.loads(f.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def check(ok,*msg):
    if not ok: raise ValueError(msg)
actors=ev/'roster-start-d3b167a46a47.csv'
check(sha(actors)=='d3b167a46a474cc753266903e82604485dc911852400e6b56a037cf7d351f6a7','initial inventory')
roster={x['actor_id']:x for x in rows(actors)}
evfile=dp/'decision-evidence-01.csv'
cache={};keys=set();observed=co.defaultdict(list);tainted=[]
for r in rows(evfile):
    f=(dp/r['proof']).resolve();raw=(dp/r['raw']).resolve()
    check(f.is_relative_to(h) and raw.parent==f.parent,'paths',f)
    num=int(r['round']);a=r['actor_id'];b=r['opponent']
    if f.name=='verified.json':
        if f not in cache:
            ver=read(f);setup=read(f.parent/'setup.json')
            check(ver['baseline_after']==[setup['baseline'],setup['dll']],f,'baseline')
            check(setup['map']==ver['game_map'] and int(ver['seed'])==int(setup['seed']),f,'setup')
            for k,v in ver['hashes'].items():check(sha(f.parent/k)==v,k)
            for k,v in ver['game_map'].items():check(sha(f.parent/'variants/cameo_unit_arena'/k)==v,k)
            idx=rows(raw);fixtures=read(f.parent/'fixtures.json')
            check(len(idx)==len(fixtures)==ver['rounds'],'round count',f)
            cache[f]=idx,fixtures,setup
        idx,fixtures,setup=cache[f];x=idx[num-1];fixture=fixtures[num-1]
        check(int(r['seed'])==setup['seed'] and fixture.get('snapshot')=='final','stale',f)
        for lhs,rhs in [('unit','actor_id'),('opponent','opponent'),('count','qty'),('enemy_count','enemy_qty'),('cost','spend'),('enemy_cost','enemy_spend'),('gap','gap'),('orientation','orientation')]:
            check(str(fixture[lhs])==r[rhs],f,lhs,rhs,fixture[lhs],r[rhs])
        for lhs,rhs in [('round','round'),('ticks','ticks'),('outcome','outcome'),('hp','hp'),('hp_pct','remaining_pct'),('enemy_hp_pct','enemy_remaining_pct')]:
            check(x[lhs]==r[rhs] or (lhs!='outcome' and float(x[lhs])==float(r[rhs])),f,lhs,rhs,x[lhs],r[rhs])
        if int(x['pre_order_damage']) or int(x['pre_order_enemy_damage']):
            tainted.append(dict(actor=a,opponent=b,game=r['game'],round=num,damage=x['pre_order_damage'],enemy_damage=x['pre_order_enemy_damage']))
        key=(setup['map']['test.lua'],setup['seed'],num)
    else:
        if f not in cache:cache[f]=read(raw),read(f.parent/'fixtures.json'),read(f)
        items,fixtures,setup=cache[f];x=items[num-1]
        check(x['actor_id']==a and x['opponent']==b and x['seed']==int(r['seed']),a,b,'identity')
        check(x['result']['round']==num and x['result']['outcome']==r['outcome'] and x['result']['hp']==int(r['hp']) and x['result']['ticks']==int(r['ticks']),f,num)
        check(x['count']==int(r['qty']) and x['enemy_count']==int(r['enemy_qty']),f,num,'quantity')
        key=(setup['map_hashes']['test.lua'],setup['seed'],num)
    check(key not in keys,'duplicate evidence',key);keys.add(key)
    for who,qty,cost in [(a,'qty','spend'),(b,'enemy_qty','enemy_spend')]:
        actor=roster[who];cap=actor['build_limit']
        check(int(r[qty])*int(actor['cost'])==int(r[cost]),who,'cost mismatch')
        check(not (cap.isdigit() and 0<int(cap)<int(r[qty])),who,'build cap')
    ours=int(r['spend']);theirs=int(r['enemy_spend'])
    check(100*abs(ours-theirs)<=5*min(ours,theirs),a,b,'spend')
    observed[a].append(r)
groups=[]
for name in sorted((dp/'decisions').glob('*-001.json')):
    d=read(name);a=d['actor_id']
    if d['evidence_hash']!=sha(evfile) and not (a=='army_plane' and not d['evidence_hash'] and not d['case_count'] and d['decision']=='unresolved'):continue
    rr=observed[a]
    check(d['price']==int(roster[a]['cost']) and len(rr)==d['case_count'],a,'decision')
    dec=d['decision']
    rr=[r for r in rr if not any(t['game']==r['game'] and t['round']==int(r['round']) for t in tainted)]
    t=[r for r in rr if r['role']=='intended'];c=[r for r in rr if r['role']=='counter']
    if dec=='retain':
        check(t and c and all(r['outcome']=='won' for r in t) and all(r['outcome']=='lost' for r in c),a,'outcomes')
        for tests in [t,c]:
            check(set((int(r['gap']),int(r['orientation'])) for r in tests)>={(4,1),(4,-1),(12,1),(12,-1)},a,'variation')
    groups.append(dict(actor=a,decision=dec,role=d['technical_scope'],evidence_count=len(rr),prior_evidence=d['prior_credit'],total_intended=len(t),total_counters=len(c),min_intended_surviving=min([float(r['remaining_pct']) for r in t],default=None),min_counter_surviving=min([float(r['enemy_remaining_pct']) for r in c],default=None),still_open=d['blocker'],integration=d['integration'],risks=d['risks'],retest=d['retest'],decision_sha256=sha(name)))
result=dict(excluded=tainted,clean=len(keys)-len(tainted),asof=datetime.now(timezone.utc).isoformat(),evidence=sha(evfile),distinct=len(keys),archives=len(cache),events=groups)
print(result['distinct'],result['archives'],[(x['actor'],x['decision'],x['evidence_count']) for x in groups])
check(len(groups)==9 and len(keys)==248,'first decision ledger drift')
with (ev/'foreman/initial-role-verification.json').open('x',encoding='utf-8') as fd:json.dump(result,fd,indent=2)
