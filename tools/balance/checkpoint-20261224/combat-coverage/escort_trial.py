"""Closed test-only weapon copies. Preserve warhead order, all old weapon consumers and all alternate armaments."""
from pressure import *
import mobile_changes as mc
from collections import defaultdict
import copy,subprocess,difflib,itertools,sys
armor={
 'tkm_technical':('tkmtechmg',dict(Medium=30,Heavy=22)),
 'ts_nod_attackbuggy':('TSRaiderCannon',dict(Medium=26,Heavy=20)),
 'ra1_allies_reconranger':('ra1_allies_reconranger_recoillessgun',dict(Medium=54,Heavy=44))}
flak={'ts_gdi_wolverine':('TSAssaultCannon',dict(Flak=550)),'ts_gdi_wolverinemkii':('TSAssaultCannonTal',dict(Flak=430))}
modules={'escort-armor-01':(armor,'Vehicle','_esc_a01'),'escort-flak-01':(flak,'Infantry','_esc_f01')}
def encode_node(d,level=1):
 text=''
 for key,v in d.items():
  if key=='$'or key.startswith('__'):continue
  s=v.get('$','')if isinstance(v,dict)else v
  assert isinstance(s,str)and '\n'not in s and '#'not in s,(key,s)
  text+='\t'*level+key+':'+(' '+s if s else'')+'\n'
  if isinstance(v,dict):text+=encode_node(v,level+1)
 return text
def makewin(original,group,changes):
 old=copy.deepcopy(original)
 mask='Air, Water, Structure, '+('Infantry'if group=='Vehicle'else'Vehicle')
 assert old['ValidTargets']=='Ground, Water, Air'and not old.get('InvalidTargets')and old['ValidRelationships']=='Ally, Neutral, Enemy'
 target=dict(copy.deepcopy(old),ValidRelationships='Enemy',ValidTargets=group,InvalidTargets=mask)
 for k,amount in changes.items():target['Versus'][k]=str(amount)
 return [dict(old,ValidTargets=mask),dict(old,ValidTargets='Ground',InvalidTargets=mask+', '+group),dict(old,ValidRelationships='Ally, Neutral',ValidTargets=group,InvalidTargets=mask),target]
def projected(w,g,delta):
 o=W[w];dst={};keys=[]
 for key,v in o.items():
  if key.startswith('__'):continue
  if not key.startswith('Warhead')or v.get('$')!='AreaDamage':dst[key]=v;continue
  assert not keys
  keys=[key,'Warhead@OtherGroundOriginal','Warhead@FriendlyOriginal','Warhead@Enemy'+g]
  dst.update(zip(keys,makewin(v,g,delta)))
 assert len(keys)==4
 return dst,keys
def materialize(label):
 md,g,suffix=modules[label]
 q=D/label;q.mkdir(exist_ok=True);files={};orig={};rec={};patch=b'';manifest=[]
 def load(f):
  if f not in files:
   raw=mc.read(mc.pathsafe(f));assert mc.canon(raw)==mc.canon(mc.baseline(f)),f
   orig[f]=raw;files[f]=mc.canon(raw).decode('utf-8')
 for n,(w,deltas)in md.items():
  a,=list(arms0(n));k,name,v,o=a;assert name==w
  ip=A[n]['__source'].split(':')[0];wp=ip.replace('vehicles.yaml','weapons.yaml');assert wp!=ip
  load(ip);load(wp)
  new=w+suffix
  assert new not in W
  projections,split=projected(w,g,deltas)
  phrase='\n\t\tWeapon: '+w+'\n'
  assert files[ip].count(phrase)==1 and files[ip].index(phrase)>files[ip].index('\n'+n+':')
  files[ip]=files[ip].replace(phrase,phrase.replace(w,new))
  view=encode_node(projections)
  files[wp]=files[wp].rstrip('\n')+'\n\n# Local trial copy. Keep all warhead positions and original class masks.\n'+new+':\n'+view
  old=W[w][split[0]]['Versus']
  manifest.append(dict(actor_id=n,trait=k,weapon=w,trial=new,valid_class=g,targets='Enemy '+g+' excluding '+projections[split[-1]]['InvalidTargets'],warhead=split[0],diff='|'.join(key+' '+old[key]+' to '+str(tgt)for key,tgt in deltas.items()),alternate='|'.join(v['Weapon']for a,v in TT[n].items()if a.startswith('Armament')and a!=k),guards='No upgrade/rank definition, price, health, armor, priority, range, reload, projectile, percentage, secondary, splash or other weapon edits. Base active rank multipliers still scale its field weapon.'))
 for f,t in files.items():
  before=orig[f];after=mc.eol_like(before,t)
  for phase,blob in [('before',before),('after',after)]:mc.save_copy(q,phase,f,blob)
  rec[f]=dict(before=mc.h(before),after=mc.h(after))
  diff=difflib.diff_bytes(difflib.unified_diff,mc.canon(before).splitlines(True),mc.canon(after).splitlines(True),('a/'+f).encode(),('b/'+f).encode())
  patch+=b''.join(line if line.endswith(b'\n')else line+b'\n\\ No newline at end of file\n'for line in diff)
 if (q/'change.patch').is_file() and not(q/'receipt.json').exists()and mc.h(mc.read(q/'change.patch'))=='c1af736da33bc2633f16111439219c6df31d431ab0de37cdfb6eff2fab851d3b':
  assert patch.replace(b'\n\\ No newline at end of file\n',b'')==mc.read(q/'change.patch')
  mc.put(q/'change.patch',patch)
 strict(q/'change.patch',patch)
 for phase,extra in [('before',[]),('after',['--reverse'])]:
  subprocess.run(['git','--no-optional-locks','-C',str(q/phase),'apply','--check','--whitespace=error',*extra,str(q/'change.patch')],check=True,capture_output=True)
 strict(q/'deltas.csv',encode(manifest))
 strict(q/'receipt.json',jsonb(dict(files=rec,head=mc.expect[1],source_zip=mc.expect[2],patch=mc.h(patch),forward=True,reverse=True,scope='Unmodified stock plus this module only. Private timing trial, not an integration patch. Full ordered local copies preserve the exact pre/post position of other damage and prone effects, leaving all source and upgrade weapons live. Require fresh inherited source check before future use.',approved_for_intake=False)))
 print(label,mc.h(patch),len(patch))
def validmask():
 base={'Ground','Air','Water'};guards={'Infantry','Vehicle','Structure'}
 sets=[set(spl(v.get('TargetTypes','')))for a in A.values()for k,v in a.items()if k.startswith('Targetable')and isinstance(v,dict)]
 assert all(not (s&guards)or s&base for s in sets)
 return [t for t in (set(k for k,b in zip(sorted(base|guards),v)if b)for v in itertools.product([0,1],repeat=6))if not(t&guards)or t&base],len(sets)
def verification(label):
 from scoped_resolution import resolve,emit,flat
 md,g,suffix=modules[label];rs,log=resolve(label,md,(),[w+suffix for w,_ in md.values()])
 ts,allmasks=validmask()
 cols=[]
 for n,(w,delta)in md.items():
  new=w+suffix;arm,=list(arms0(n));key=arm[0]
  assert log['actor_changes'][n]=={'/'+key+'/Weapon':[w,new]}
  a=copy.deepcopy(TT[n]);a[key]['Weapon']=new
  assert {c.key:flat(c) for c in rs.resolve(n).children}==a,(n,'unrelated actor change')
  want,ks=projected(w,g,delta);actual=log['additions'][new]
  assert actual==want,(n,[k for k in set(actual)|set(want)if actual.get(k)!=want.get(k)])
  assert list(actual)==list(want)
  stock=W[w];assert [k for k in stock if k.startswith('Warhead')]==[k for k in actual if k.startswith('Warhead')and k not in ks[1:]]
  old=stock[ks[0]]
  for rel,t in itertools.product(['Enemy','Ally','Neutral'],ts):
   impacted=lambda x:rel in tag(x['ValidRelationships'])and bool(good(x,t))
   hits=[k for k in ks if impacted(actual[k])]
   assert len(hits)==int(impacted(old)),(n,t,rel,hits)
   if not hits:continue
   k,=hits;v=actual[k]
   changed=rel=='Enemy'and g in t and not t&tag(want[ks[-1]]['InvalidTargets'])
   assert (k==ks[-1])==changed
   for category in ('Versus','PercentageVersus'):
    expected=dict(old[category]);expected.update({p:str(t)for p,t in delta.items()}if changed and category=='Versus'else{})
    assert v[category]==expected
   for z0,v0 in old.items():
    if z0 not in ('ValidTargets','InvalidTargets','ValidRelationships','Versus'):assert v[z0]==v0
   cols.append(dict(actor=n,tags=','.join(sorted(t)),relation=rel,branch=k,changed=changed))
 log['guards']=dict(active_targetable_traits=allmasks,combinations=len(cols),projection='Every concrete Targetable containing Vehicle, Infantry or Structure also contains Ground, Air or Water. Exhaust all unions under that invariant and all three relationships. Valid branch exactly once for each original mask. The stock warhead sequence and all undeclared columns stay intact.',limits='The stock branch is copied. Upgrades that switch weapon IDs are untouched and may invert against the modified base. Native parse, acquisition and runtime required. No approval or shared edit.')
 strict(D/label/'masks.csv',encode(cols))
 emit(label,log)
if __name__=='__main__':
 for label in sys.argv[1:]:
  if label.startswith('check-'):verification(label[6:])
  else:materialize(label)
