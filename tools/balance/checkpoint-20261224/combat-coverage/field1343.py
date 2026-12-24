from cross_receipts import *
file,=f.glob('verified/0025*.json')
for x in jload(file)['items']:
 report=D.parent/x['proof'];assert lp.hashfile(report)==x['sha256']
 add(x['id'],2,dict(independent_stage=x['state'],technical_review=x['asof'],technical_review_open=x['open'],blocker=x['open']),[file,report])
logs=f/'routes1340';cross=f/'crosswalk1340';seen=f/'field1340'
paths=[logs/'appearances.csv',logs/'review-signals.csv',logs/'upgrade-overlap.csv',cross/'combat.csv',seen/'actors.csv',D/'tech-effects.csv']
a,b,c,d,e0,t=map(readcsv,paths)
out=[]
for n in ('scrin_annihilator_tripod','scrin_reaper_tripod','scrin_ravager'):
 k,=[x for x in b if x['id']==n];l,=[x for x in d if x['id']==n]
 assert k['opponents']==l['field_opponents']==k['different_maps']==l['field_maps']=='1'
 assert l['clean_targets']=='3'
 records=[x for x in a if x['id']==n];assert len(records)==2
 for x in records:
  assert x['own']==x['ordered']=='1'and x['opponent']=='ts_gdi'and x['map']=='Border Duel'
  own={y['actor']:y for y in e0 if (y['seat'],y['uid'])==(x['seat'],x['uid'])}
  gate='scrin_stasis_chamber'if n=='scrin_ravager'else 'scrin_technology_assembler'
  placed=int(own[gate]['first_placed']);q=int(x['queued']);r=int(x['ready']);ch=int(own['scrin_warp_chasm']['first_placed'])
  assert placed<=q<r
  if n!='scrin_ravager':assert int(own['scrin_warp_gate']['first_placed'])<q<r<ch
  out.append(dict(actor=n,uid=x['uid'],map=x['map'],enemy=x['opponent'],gate=gate,placed=placed,queued=q,ready=r,gap=r-q,warp_chasm=ch,above=x['above_starts'],created=x['created'],lost=x['lost'],combat_credit=x['combat_credit'],upgrade_overlaps='|'.join(y['research']for y in c if y['consumer']==n and y['uid']==x['uid']),conditions='|'.join(y['prerequisite']for y in t if y['consumer']==n)))
dest=D/'role-1418/field-1340.csv';strict(dest,encode(out))
for n in sorted({v['actor']for v in out}):
 add(n,1,dict(field_scope='Two matching seats, one opponent TS GDI on Border Duel. Three targets refers to scripted objectives only. No upgrade activation inferred.',field_audit='role-1418/field-1340.csv'),paths+[dest])
