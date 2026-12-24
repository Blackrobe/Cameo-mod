import csv,json,collections,hashlib,re,pathlib
from pathlib import Path
D=Path.cwd()
F=D.parent/'foreman'
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
mt={x['actor_id']:x for x in read('actors.csv')}

from cross_receipts import add
F=D.parent/'foreman'
a=F/'field1400/actors.csv';q=F/'crosswalk1400/questions.csv'
for n,seq,floors,credits,basis in [
('cabal_rocketcyborg',4,[50,55.057,84.624],[2420,120,2360,12240],'650. Flak HP per credit 69.23 vs Bazooka 68.18, slower 40 vs 50 with longer reach. Four vs two Battle Tanks 2600 each floor 50%, six Bazookas 2640 floor 57.744%, three Ascended 2700 floor 64.517%. Same enemy, separate starts. Orca 3250 vs 3400 floor 84.624%. Two rifle lines stop it. Price the base three-shot burst only.'),
('cabal_dissolver',2,[59.046,36.619],[120,0,450,1910],'725. Sustained attack with regeneration included in observed results. 50k Flak, speed 40, range 5.02 vs Shock 44k None, 50, 7 at 400. Same 2790 light armor group at 2900 vs 2800 spend, floors 36.619% vs 45.134%. Heavy victory floors 59.046% vs 52.292% at different scales. Both fail rifle screens. No premium for AA or speculative healing.')]:
 rows=[r for r in read(q) if r['who']==n and r['pack']=='army-cabal-trial']
 assert sorted(float(r['least'])for r in rows if int(r['won'])==4)==sorted(floors)
 assert sum(int(r['lost']) for r in rows if 'minigunner' in r['against'])==8
 g=[next(r for r in read(a)if r['actor']==n and r['uid'].startswith(u))for u in ('fbf0e','38a30','39b74','efa29')]
 assert all(int(r['first_queued'])<int(r['first_ready'])<int(r['earliest_above_start_count'])for r in g)
 assert [int(r['combat_kill_credit'])for r in g]==credits
 add(n,seq,dict(stage='base_job_and_price_verified',price_status='verified',price_basis=basis,phase_review='lead_base_price_pending_independent_review',field_scope='Field04 games 37-40 vs Scrin and TD GDI. Queue then ready then above starts in all four. Whole-game combat credit '+str(credits)+'. No stock-only attribution.',blocker='Independent base review pending. No repeat requested.',retest='Reopen on relevant acquisition, weapon, opponent or price change or contrary screened role evidence.',risks='Assisted games. Rank, upgrades and mixed formation effects unpriced. Earlier Army co-load limits exact HP attribution. No individual kill timing or payment inference.',owner_acceptance='pending'),[a,q,F/'field04-image-use-37-40.json',F/'cabal-after-04.json'])
