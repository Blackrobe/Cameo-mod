"""Review only the first Army Men rocket infantry product decision against raw combat and text evidence."""
from pathlib import Path
import sys,importlib.util,csv,json,hashlib,re,collections
from datetime import datetime,timezone
ev=Path(__file__).resolve().parents[1]
worker=ev/'combat-coverage'
spec=importlib.util.spec_from_file_location('review',ev/'foreman/review_receipts4.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
read,sha,require=audit.read,audit.sha,audit.true
data=ev/'roster-start-d3b167a46a47.csv'
actors={r['actor_id']:r for r in csv.DictReader(data.open(encoding='utf-8-sig'))}
actor='army_bazooka'
require(actors[actor]['cost']=='440' and actors[actor]['armor']=='Flak' and actors[actor]['hp']=='30000','cost/kit mismatch')
proof={};records=[];seen={};accepted={}
required={'td_gdi_battletank','td_gdi_orca','td_nod_lighttank','td_nod_apacheattackhelicopter'}
for group,suffix in [('army-locked-compare',''),('army-more-locked-lean-v2','-batch-03'),('army-more-locked-lean-v2','-batch-04')]:
    arr=[]
    for arm in ('baseline','candidate'):
        d=ev/'harness'/group/(arm+suffix); result,total,flags,different,exc,dupes=audit.arena(d,'harness',actors,seen)
        require(not flags and not exc and not dupes,(d,flags,exc))
        ini=read(d/'setup.json'); arr.append(ini)
        proof[str(d.relative_to(ev))]={x:sha(d/x) for x in ['setup.json','receipt.json','fixtures.json','actor_receipts.json']}
        for obj in read(d/'actor_receipts.json'):
            if obj['actor_id']!=actor or obj['role']=='control':continue
            opp=obj['opponent'];winning=opp in required;role='intended' if winning else 'counter'
            require(obj['cost']==440 and obj['hp']==30000 and obj['role']==role and obj['enemy_cost']==int(actors[opp]['cost']),opp)
            r=obj['result'];require(r['outcome']==('won' if winning else 'lost'),(opp,r['outcome']))
            require(r['enemy_hp' if winning else 'hp']==0,'elimination')
            hp=r['hp' if winning else 'enemy_hp']
            pct=round(100*hp/(obj['hp']*obj['count'] if winning else obj['enemy_hp']*obj['enemy_count']),3)
            require(abs(pct-r['hp_pct' if winning else 'enemy_hp_pct'])<0.002 and pct>=50,'non-decisive')
            records.append(dict(arm=arm,role=role,opponent=opp,seed=ini['seed'],case=r['round'],expense=440*obj['count'],opposition=obj['enemy_cost']*obj['enemy_count'],gap=obj['gap'],orientation=obj['orientation'],outcome=r['outcome'],winner_pct=pct,source=str(d.relative_to(ev))))
    require(all(arr[0][k]==arr[1][k] for k in ('fixtures_sha256','seed','dll_hash','map_hashes','factions')),group)
for arm in ('baseline','candidate'):
    summary={}
    for opp in required|{'td_gdi_minigunner','td_nod_minigunner'}:
        tests=[r for r in records if r['arm']==arm and r['opponent']==opp]
        require(len(tests)==4 and {(r['gap'],r['orientation']) for r in tests}=={(4,1),(4,-1),(12,1),(12,-1)},(opp,arm))
        summary[opp]=dict(min_winner_pct=min(r['winner_pct'] for r in tests),victories=sum(r['outcome']=='won' for r in tests))
    accepted[arm]=summary
native=read(ev/'foreman/army-01-native-proof.json')['delta']['army_bazooka.yaml']
require(native['delta']==['-\tDescription: template_scout_infantry.description','+\tDescription: actor_e3.description'],'gameplay diff')
pkg=ev/'foreman/intake/army-bazooka-01'
record=read(pkg/'proposed.json')
require(record['patch_sha256']==sha(pkg/'proposed.patch')==sha(worker/'army-bazooka-tooltip/change.patch'),'patch changed')
tree=Path.home()/'repo/Cameo-mod-worktrees/balance-20261224-integration'
m=tree/'mods/cameo'; manifest=(m/'mod.yaml').read_text('utf-8-sig')
includes=[m/r.split(': ',1)[1] for r in manifest.splitlines() if r.startswith('Include: ')]
activated=[]
for x in [m/'mod.yaml',*includes]:
    for line in x.read_text('utf-8-sig').splitlines():
        if '|' not in line or '.ftl' not in line or line.strip().startswith('#'):continue
        sub=line.split('|',1)[1].strip()
        if 'ContentPacks|' in line:f=m/'ContentPacks'/sub
        elif 'cameo|' in line:f=m/sub
        else:continue
        if not f.is_file():continue
        t=f.read_text('utf-8-sig')
        match=re.search(r'(?m)^actor_e3\s*=\s*\n\s+\.description\s*=\s*([^\n]+)\n\s+([^\n]+)\n\s+([^\n]+)',t)
        if match:activated.append((str(f.relative_to(tree)),sha(f),list(match.groups())))
require(len(activated)==1 and 'Strong vs Tanks, Aircraft' in activated[0][2] and 'Weak vs Infantry' in activated[0][2],activated)
doc=dict(checked_at=datetime.now(timezone.utc).isoformat(),actor=actor,category='Technical role and tooltip only',decision='Retain chassis and weapons against selected TD tanks, aircraft and rifle counters. Replace the scouting tooltip. Price and wider balance remain open.',actors_sha256=sha(data),proof=proof,combat=records,summaries=accepted,fluent=activated,patch=record['patch_sha256'],unresolved=['Exact comparative price efficiency, peer behavior and mixed forces','Post-registration Army Men economy, natural usage and timing','Human gameplay and visual acceptance'])
with (ev/'foreman/bazooka-01-role.json').open('x',encoding='utf-8') as fp:json.dump(doc,fp,indent=2)
print('Verified',len(records),'starts',accepted['baseline'],'text',activated[0][0])
