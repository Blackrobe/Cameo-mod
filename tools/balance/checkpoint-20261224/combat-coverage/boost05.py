from cross_receipts import *
root=D.parents[1]/'scrin-six-hours-20261223'
src=root/'report/interactions/field.csv';data=readcsv(src)
folder=root/'runs/seal-s50-field-gdi-33697'
check=jload(folder/'verified.json')
assert len(data)==check['rounds']==10 and all(lp.hashfile(folder/n)==sha for n,sha in check['hashes'].items())
for a,b in zip(data,readcsv(folder/'results.csv'),strict=True):
 assert a['game']==folder.name and all(a[k]==v for k,v in b.items())
 assert a['approach_damage']==a['exit_damage']and int(a['approach_damage'])=={'Medium':33120,'Heavy':39560}[a['armor']]
 assert int(a['center_damage'])==({'Medium':43056,'Heavy':51424}[a['armor']]if a['colour']in ('green','blue')else int(a['approach_damage']))
assert len(set((a['colour'],a['armor'])for a in data))==10
doc=f/'rules-reader/integration-03.json';rule={k.lower():v for k,v in jload(doc)['rules'].items()}['scrin_devourer_tank']
assert 'TerrainTypes: Tiberium, BlueTiberium\n\tCondition: converting'in rule and 'Modifier: 130\n\tRequiresCondition: converting'in rule
strict(D/'combined-05/conversion.json',jsonb(dict(historical=lp.hashfile(src),raw=check['hashes'],run=folder.name,active_rules=lp.hashfile(doc),scope='Prior scripted beam interval, not mixed or field04 gameplay. 130% conversion on green or blue only, absent at both approach and exit windows. The heavy interval is 51424 rather than 51428. Preserve measured rounding and avoid any single-pulse claim. No red or gold. Combined05 requires dry terrain.',cases=data)))
file,=f.glob('verified/0019*.json')
for x in jload(file)['items']:
 rep=D.parent/x['proof'];assert lp.hashfile(rep)==x['sha256']
 add(x['id'],2,dict(independent_stage=x['state'],technical_review=x['asof'],technical_review_open=x['open'],phase_review='technical_power_only',blocker=x['open']),[file,rep])
