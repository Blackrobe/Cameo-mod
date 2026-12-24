import csv,json,collections,hashlib,re,pathlib
from pathlib import Path
D=Path.cwd()
F=D.parent/'foreman'
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as stream:return list(csv.DictReader(stream))
mt={x['actor_id']:x for x in read('actors.csv')}
from cross_receipts import add
for row in read('verdicts-1415.csv'):
 n=row['id']
 if n not in ('scrin_annihilator_tripod','scrin_reaper_tripod'):continue
 add(n,3,dict(stage='base_job_and_price_verified',price_status='verified',price_basis=row['judgment'],phase_review='lead_base_price_pending_independent_review',field_scope='08361 and 35a13, same TS GDI opponent. Assembler placement precedes first queue and readiness in both.',blocker='Independent price acceptance pending.',retest='Reopen on changed counter, promotion, attack or contrary practical evidence.',risks='Large formations. One opponent and map observed. No AA or ability claim. Zone Trooper wins seven of eight, Reaper escapes once.',owner_acceptance='pending'),[D.parent/p for p in row['proof'].split(' | ')])
