import csv,json,collections,hashlib,re,pathlib
from pathlib import Path
D=Path.cwd()
F=D.parent/'foreman'
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
mt={x['actor_id']:x for x in read('actors.csv')}
q1200=F/'routes1200'
rev={x['id']:x for x in read(q1200/'review-signals.csv')}
obs=read(q1200/'appearances.csv')
def im(k):return json.loads((F/'rules-reader'/(k+'.json')).read_bytes())

e=D.parent/'economy/field04-cabal-reciprocals-20261224T0602Z'
dirs=sorted(e.glob('economy_*'))
out=D/'review-1316';out.mkdir(exist_ok=True)
def save(n,rows):
 with (out/n).open('x',encoding='utf-8',newline='')as f:
  z=csv.DictWriter(f,fieldnames=rows[0]);z.writeheader();z.writerows(rows)
verdict={
'ixian_mongoose':'hold, 2/12 against armor and scouts. Check rocket travel and AA before buffing.',
'asianalliance_veteranarcher':'hold, 2/24 across both packs. Check anti-vehicle delivery and separately test air.',
'ra1_soviets_heavytank':'retain scout suppression and launcher vulnerability only. One Battle Tank win and one timeout, no universal tank requirement.',
'harkonnen_sardaukar':'retain ground vehicle role. Split rifle results, AA open, hold price.',
'ixian_heavykodatank':'retain Battle Tank pressure only. Check Humvee leak and launcher reversal by approach.',
'ixian_kodatank':'hold. Peer Titan result cannot settle mixed Humvee or Battle Tank losses.',
'ts_gdi_hovermlrs':'hold. Verify delivery against moving armor and aircraft separately.',
'ts_gdi_falconenforcer':'hold. Verify time to hit and armor damage before repricing.',
'ts_nod_attackcycle':'hold. Check mobile raiding and escape, weak in static anti-vehicle contact.',
'asianalliance_japanesesamurai':'retain narrow launcher suppression. Hold on Humvee leak, minigunner and melee peer.',
'cabal_mantis':'hold. Test frontal contact, beam cadence and effective damage against stationary line and moving Scout.'}
rows=[]
for i in range(12,19):
 p=F/f'w3-{i}';ids=(D/f'wave3-{i}/ids.txt').read_text().split()
 ok=(p/'proof.json').exists()
 if ok:
  proof=json.loads((p/'proof.json').read_bytes())
  for k in ['pairs','rounds']:assert hashlib.sha256((p/(k+'.csv')).read_bytes()).hexdigest()==proof[k]
  pairs=read(p/'pairs.csv');assert len(pairs)==36 and len(read(p/'rounds.csv'))==144
 for n in ids:
  items=[x for x in pairs if x['subject']==n]if ok else []
  assert len(items)==(6 if ok else 0)
  rows.append(dict(pack=i,actor=n,cost=mt[n]['cost'],role=mt[n]['effective_player_description'],judgment=verdict.get(n,'hold for review')if ok else 'hold, no sealed receipt',evidence=proof['pairs'] if ok else '',wins_losses_timeouts_margin_floor='|'.join(x['target']+' '+ '/'.join(x[k]for k in ['won','lost','timeout','minimum_hp_margin'])for x in items)))
save('w3.csv',rows)
routes={(x['uid'],x['seat'],x['id']):x for x in read(F/'routes1312/appearances.csv')}
field=[]
for a in dirs:
 p,=a.rglob('cameo-ai-matches.jsonl')
 for x in map(json.loads,p.read_text(encoding='utf-8-sig').splitlines()):
  for u in x['arsenal']:
   n=u['type'];key=x['game_uid'],x['player']['seat'],n
   if key not in routes:continue
   v=routes[key];assert int(v['created'])==u['created']
   field.append(dict(match=a.name,**{k:v[k]for k in 'uid seat faction id created lost queued ready above_starts first_related_change possible_before_change insurance_pct result'.split()},credit=u['killed_value'],victims=json.dumps(u['killed_by_victim']),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
save('field.csv',field);print(len(rows),len(field))
