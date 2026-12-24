from cross_receipts import *
from pathlib import Path
import hashlib,json
sc=D/'scout-vehicle-03';joint=D/'joint-02';ff=f/'fusion-verified-01.json'
assert lp.hashfile(ff).startswith('57d7b807c49c')
for n in ('scrin_reactor','scrin_fusion_reactor','scrin_upgrade_fusion_reactor'):
 add(n,1,dict(phase_review='power_gate_verified',technical_scope='Keep current baseline for power access, conversion and paid queue mechanics. Price conditional on dependent roles and real opposition.',field_scope='8 games, 9 subsidized seats. 93bbb queues 5685/14469/17175, ready 19201. 13516 first-request latency, 2026 from last request. Three centers placed before readiness, another after. Losses are not proof of cancellation. Other eight 1204–1205 ticks.',blocker='Normal placement after debit, tech denial and cross-faction tradeoff remain. Prior purchases cannot establish survivor count.',retest='Use real live reactor count at upgrade tick and paid plant placement. Separate queue interruptions from purchase duration.'),[ff,D/'fusion-01/queue-chronology.csv'])
targets={'td_gdi_battletank','td_nod_lighttank','scrin_devourer_tank','ts_gdi_titan'}
data=[];refs=[sc/'receipt.json',sc/'resolved.json',sc/'masks.csv',joint/'matchup.csv']
for arm in ('stock','trial'):
 p=f/('joint02-'+arm);g=jload(p/'proof.json');assert g['questions']==lp.hashfile(joint/'pairs.csv')
 refs.append(p/'proof.json')
 for q in ['pairs','rounds']:
  assert g[q]==lp.hashfile(p/(q+'.csv'));refs.append(p/(q+'.csv'))
 if arm=='trial':
  assert all(g['file_delta'][q]==v for q,v in jload(sc/'receipt.json')['files'].items())
 else:assert not g['file_delta']
 data.append(readcsv(p/'rounds.csv'))
for a,b in zip(*data,strict=True):assert all(a[k]==b[k]for k in 'actor_id opponent round gap orientation spend opponent_spend seed'.split())
ids=['tkm_technical','ts_nod_attackbuggy']
report=[]
for n in ids:
 rows=[[x for x in d if x['actor_id']==n and x['opponent']in targets]for d in data]
 assert len(rows[0])==(16 if n==ids[0]else 12)
 assert all(x['outcome']=='lost'for x in rows[1])
 assert sum(x['outcome']=='won'for x in rows[0])==len(rows[0])-(n==ids[0])
 low=min(abs(float(x['margin_pct']))for x in rows[1]);assert low>42
 for x in rows[1]:
  report.append(dict(subject=n,opponent=x['opponent'],round=x['round'],stock=data[0][int(x['round'])-1]['outcome'],trial=x['outcome'],enemy_remaining_pct=-float(x['margin_pct']),spend=x['spend'],opposing=x['opponent_spend']))
 role='Scout anti-infantry role remains incomplete. Keep AP replacement and Berezka add-on separate.' if n==ids[0]else 'Buggy 3/4 vs TS GDI and 0/4 vs RA1. It still defeats Orca 4/4 despite its aircraft weakness text. Laser and grenade remain separate.'
 add(n,1,dict(decision='change',scope_verification='verified_counter_only',stage='hostile_armor_correction',technical_scope='Accept scout-only hostile Medium/Heavy correction for controlled integration testing. No offensive role or price clearance.',price_status='unresolved',reason=f'{len(rows[0])-(n==ids[0])}/{len(rows[0])} tank wins to zero. Opposing HP minimum {low}%. Same tank budgets, no counterpart weapon edits. TD rifle pressure changes only apply to rifle opponents.',blocker=role,risks='Mixed armors, upgrade replacement, changed role versus transport or support, and stock rifle residuals. Same seed does not guarantee shared RNG state after first change.',retest='Separate scout overlay in mixed field play. Check TKM NATO and Berezka alternatives, TS Nod laser and auxiliary grenade and genuine air control. Keep original TD profiles separate.',price_basis='Keep price fixed for contrast. Do not charge for an unearned anti-tank role.',integration='proposed_scout_only',validated_revision='scout-vehicle-03',case_count=len(rows[0]),counter_cases=len(rows[0]),primary_cases=0),refs)
strict(sc/'armor-review.csv',encode(report))
print('standalone exposure',len(report))
