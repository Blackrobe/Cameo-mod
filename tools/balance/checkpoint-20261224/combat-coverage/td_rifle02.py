"""Three-arm test from stock only. Never edits the isolated tree, a driver, a manifest or an existing trial."""
from wave3 import *
from td_scout import rifles,cars,mounted,root as loc
import mobile_changes as mc
import json, difflib, copy, subprocess,sys
from itertools import product
label='td-rifle-02'
trial=D/label
template=D/'td-scout-01'
cal={'Scout':24,'Light':20,'Medium':12,'Heavy':8,'Wood':44,'Concrete':22}
orig={'Scout':156,'Light':118,'Medium':79,'Heavy':68,'Wood':132,'Concrete':66}
pct={'Scout':12,'Light':9,'Medium':6,'Heavy':3,'Wood':10,'Concrete':4}
arms2=['flat','pct']
controls={'infantry':cb,'rockets':G1,'unrelated':L}
assert all(jload(template/'receipt.json')['files'][p]['before']==mc.h(mc.read(template/'before'/p))and mc.canon(mc.read(template/'before'/p))==mc.canon(mc.baseline(p))for p in jload(template/'receipt.json')['files'])
def inline_table(d,level):
 t=''
 for k,v in d.items():
  if k=='$':continue
  t+='\t'*level+k+':'
  if isinstance(v,dict):
   assert v.get('$','')==''
   t+='\n'+inline_table(v,level+1)
  else:
   assert isinstance(v,str)and '\n'not in v
   t+=' '+v+'\n'
 return t
def deliver(n,m):
 weapon=n+'_minigun'
 gun=weapon+'_t02'
 stock=W[weapon]['Warhead@Bullet_Light']
 assert stock['InvalidTargets']=='Air'and stock['ValidTargets']=='Ground, Water, Air' and stock['ValidRelationships']=='Ally, Neutral, Enemy'
 assert all((int(stock['Versus'][k]),int(stock['PercentageVersus'][k]))==(orig[k],pct[k])for k in cal)
 change='Versus'if m=='flat'else'PercentageVersus'
 data=dict(ValidRelationships='Enemy',InvalidTargets='Air, Infantry')
 data[change]={k:str(f if m=='flat'else 0)for k,f in cal.items()}
 line=dict(stock,ValidTargets='Infantry',ValidRelationships='Enemy')
 allied=dict(stock,ValidRelationships='Ally, Neutral')
 dst=gun+':\n\tInherits: '+weapon+'\n\tWarhead@Bullet_Light:\n'+inline_table(data,2)
 for name,sub in [('OriginalInfantry',line),('OriginalAllies',allied)]:
  dst+='\tWarhead@'+name+': AreaDamage\n'+inline_table(sub,2)
 return dst+'\n',gun
def revise(n,team,mode):
 source=lambda k:mc.canon(mc.read(template/'before'/k)).decode('utf-8')
 ip=loc+team+'/yaml/infantry.yaml';wp=loc+team+'/yaml/weapons.yaml'
 live=n+'_minigun'
 private,gun=deliver(n,mode)
 sig='\tArmament@PRIMARY:\n\t\tWeapon: '
 t=mc.part(source(ip),n,[(sig+live+'\n',sig+gun+'\n')])
 if team=='GDI':
  anchor='E1: #map import compatibility\n\tInherits: td_gdi_minigunner\n'
  assert t.count(anchor)==1
  t=t.replace(anchor,anchor+sig+live+'\n')
 w=source(wp)
 assert w.count('\n'+live+':\n')==1 and gun+':' not in w
 return {ip:t,wp:w.replace('\n'+live+':\n','\n'+private+live+':\n')}
def prepare():
 trial.mkdir(exist_ok=True)
 for mode in arms2:
  folder=D/(label+'-'+mode);patch=b'';rec={}
  for n,team in zip(rifles,['GDI','Nod']):
   for path,t in revise(n,team,mode).items():
    ref=mc.read(template/'before'/path);new=mc.eol_like(ref,t)
    for stage,v in [('before',ref),('after',new)]:mc.save_copy(folder,stage,path,v)
    rec[path]=dict(before=mc.h(ref),after=mc.h(new))
    patch+=b''.join(difflib.diff_bytes(difflib.unified_diff,mc.canon(ref).splitlines(True),mc.canon(new).splitlines(True),('a/'+path).encode(),('b/'+path).encode()))
  strict(folder/'change.patch',patch)
  for phase,extra in [('before',[]),('after',['--reverse'])]:
   subprocess.run(['git','--no-optional-locks','-C',str(folder/phase),'apply','--check','--whitespace=error',*extra,str(folder/'change.patch')],check=True,capture_output=True)
  strict(folder/'receipt.json',jsonb(dict(files=rec,head=mc.expect[1],source_zip=mc.expect[2],patch=mc.h(patch),forward=True,reverse=True,scope='Private trial only. Before tree is stock. Do not use the experimental TD-scout-01 overlay as a parent.',arm=mode,approved_for_intake=False)))
  print(mode,mc.h(patch))
def cases():
 a,b=rifles
 spec=[(L,'ra1_allies_ranger','control','unchanged','Unchanged first pair across all arms, exact raw control.'),
 (a,b,'peer','infantry','Both Flak field rifles remain ordinary. Timings do not have to agree after prior stochastic fights.'),
 (a,cb,'intended','infantry','Enemy Heavy infantry remains on original branch, never the armor experiment.'),
 (b,G1,'intended','infantry','Ordinary anti-rocket role. Compare infantry-only damage, openings and counters.'),
 (b,GH,'counter','Scout','TD GDI Humvee, original stock mounted weapon.'),
 (a,NB,'counter','Scout','TD Nod Buggy, original stock mounted weapon.'),
 (b,'ts_nod_attackbuggy','counter','Scout','Independent Tiberian Sun anti-personnel scout.'),
 (a,WL,'counter','Light','TS Wolverine, Light class.'),
 (b,WL,'counter','Light','Repeat against exact same Light class for Nod.'),
 (a,'ra1_soviets_gatlingtank','counter','Medium','Unmodified promoted Medium Gatling Tank. No purchase claim.'),
 (a,'ra1_allies_mediumtank','counter','Heavy','Allied Medium Tank actually has Heavy armor.'),
 (b,GT,'counter','Heavy','GDI Battle Tank has Heavy armor.')]
 rows=[];st=[];md=[]
 for n,t,role,kind,note in spec:
  if kind in cal:assert field(A[t],'Armor','Type')==kind and 'Infantry'not in targets(t)
  if kind=='infantry':assert 'Infantry'in targets(t)
  assert lock(n,t) and lock(t,n) and attrs(n)['ai']==attrs(t)['ai']=='AttackAnything'
  x=matchrow(n,t,role,note,'both_ai',kind);assert x,(n,t)
  assert int(x['subject_count'])*price(n)==x['subject_spend'] and int(x['opponent_count'])*price(t)==x['opponent_spend']
  assert abs(x['subject_spend']-x['opponent_spend'])*20<=min(x['subject_spend'],x['opponent_spend'])
  rows.append(x)
  st.append(dict(actor_id=n,opponent=t,role=role,case='both_ai',subject_stance='AttackAnything',opponent_stance='AttackAnything',baseline='matched_frozen_stock',rounds='',control_sha256='',control_seed='',subject_spend=x['subject_spend'],opponent_spend=x['opponent_spend'],control_wins='',control_timeouts='',control_own_hp_floor='',control_enemy_hp_floor=''))
  md.append(dict(actor_id=n,opponent=t,role=role,request_order=len(rows),kind=kind,opponent_armor=field(A[t],'Armor','Type'),subject_gate=r[n]['prerequisites'],opponent_gate=r[t]['prerequisites'],subject_spend=x['subject_spend'],opponent_spend=x['opponent_spend'],actual_controls=note))
 assert len(rows)==12
 mc.casefile(trial,rows);strict(trial/'stances.csv',encode(st));strict(trial/'matchup.csv',encode(md))
def verify(mode):
 from scoped_resolution import resolve,emit,flat
 q=label+'-'+mode;guns=[n+'_minigun_t02'for n in rifles]
 _,data=resolve(q,rifles,(),guns)
 validation=[]
 for n,gun in zip(rifles,guns):
  old=n+'_minigun';stock=W[old];s=stock['Warhead@Bullet_Light']
  assert data['actor_changes'][n]=={'/Armament@PRIMARY/Weapon':[old,gun]}
  trial=data['additions'][gun];stockwep={k:v for k,v in stock.items()if not k.startswith('__')}
  expected=copy.deepcopy(stockwep)
  expected['Warhead@OriginalInfantry']=dict(s,ValidTargets='Infantry',ValidRelationships='Enemy')
  expected['Warhead@OriginalAllies']=dict(s,ValidRelationships='Ally, Neutral')
  obj=expected['Warhead@Bullet_Light'];obj.update(ValidRelationships='Enemy',InvalidTargets='Air, Infantry')
  obj['Versus'if mode=='flat'else'PercentageVersus'].update({k:str(v if mode=='flat'else 0)for k,v in cal.items()})
  assert trial==expected,{k for k in set(trial)|set(expected)if trial.get(k)!=expected.get(k)}
  assert all(expected['Warhead@Bullet_Light'][k]['Shield']==s[k]['Shield']for k in ['Versus','PercentageVersus'])
  # Examine all resolved entries for every ground-bearing infantry mask including dual Vehicle + Infantry.
  for a,h in A.items():
   for t,defn in h.items():
    if not t.startswith('Targetable')or not isinstance(defn,dict):continue
    types=set(spl(defn.get('TargetTypes','')))
    if 'Infantry'in types and not types&{'Ground','Water','Air'}:raise ValueError((a,t,types))
  def hits(w,tags,rel):return rel in spl(w['ValidRelationships'])and bool(tags&set(spl(w['ValidTargets'])))and not tags&set(spl(w.get('InvalidTargets','')))
  for v in product([0,1],repeat=6):
   ts={k for k,b in zip(['Ground','Water','Air','Infantry','Vehicle','Structure'],v)if b}
   if 'Infantry'in ts and not ts&{'Ground','Water','Air'}:continue
   for rel in ['Enemy','Ally','Neutral']:
    entries=[k for k,v in trial.items()if k.startswith('Warhead')and v.get('$')=='AreaDamage'and hits(v,ts,rel)]
    assert len(entries)==int(hits(s,ts,rel)),(ts,rel,entries)
    if not entries:continue
    if rel!='Enemy'or 'Infantry'in ts:
     assert entries==['Warhead@OriginalInfantry'if rel=='Enemy'else'Warhead@OriginalAllies']
     e=trial[entries[0]]
     assert all(e[k]==v for k,v in s.items()if k not in ('ValidTargets','ValidRelationships'))
    else:assert entries==['Warhead@Bullet_Light']
    validation.append((n,sorted(ts),rel,entries[0]))
 data['validation']=dict(valid_class_relationship_combinations=len(validation),original_field_unchanged=True,no_garrison_or_upgrade_delta=True,shield_tables_and_hit_effects_unchanged=True,credit='Static profile arithmetic only. Trial arms need native, stance, same-seed and direct gameplay proof. First target score may change from flat Versus. Infantry prioritized over Vehicle for mixed Archon.')
 emit(q,data)
if __name__=='__main__':
 for k in sys.argv[1:]:
  if k=='make':prepare();cases()
  elif k in arms2:verify(k)
  else:raise ValueError(k)
