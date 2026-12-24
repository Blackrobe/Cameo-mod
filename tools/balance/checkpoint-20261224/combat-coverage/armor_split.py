"""Isolated split of the two directly supported changes in joint-01. No live writes."""
from escort_trial import *
from td_rifle02 import rifles,revise,loc,cal
from scoped_resolution import resolve,emit,flat
parts=('td-vehicle-03','scout-vehicle-03','joint-02')
R0={n:(n+'_minigun',{k:cal[k]for k in ('Scout','Light','Medium','Heavy')},'_veh03') for n in rifles}
S0={n:(w,d,'_esc_a01')for n,(w,d) in armor.items() if n in ['tkm_technical','ts_nod_attackbuggy']}
def config(name):
 return {**(R0 if name!=parts[1]else{}),**(S0 if name!=parts[0]else{})}
def projection(n,wd,delta):
 if n in S0:return projected(wd,'Vehicle',delta)
 src=W[wd]
 key='Warhead@Bullet_Light';o=src[key]
 assert o['ValidTargets']=='Ground, Water, Air'and o['InvalidTargets']=='Air'and o['ValidRelationships']=='Ally, Neutral, Enemy'
 mask='Air, Water, Structure, Infantry'
 a=dict(o,ValidTargets=mask)
 b=dict(o,ValidTargets='Ground',InvalidTargets=mask+', Vehicle')
 c=dict(o,ValidTargets='Vehicle',InvalidTargets=mask,ValidRelationships='Ally, Neutral')
 e=dict(c,ValidRelationships='Enemy',Versus=dict(o['Versus'],**{k:str(x)for k,x in delta.items()}))
 ks=[key,'Warhead@OtherGroundOriginal','Warhead@FriendlyOriginal','Warhead@EnemyVehicle']
 res={}
 for k,v in src.items():
  if k.startswith('__'):continue
  if k==key:res.update(zip(ks,(a,b,c,e)))
  else:res[k]=v
 return res,ks
def build(name):
 q=D/name;md=config(name);stuff={};changes=[];patch=b'';files={}
 for n,(wd,delta,suf)in md.items():
  new=wd+suf;want,ks=projection(n,wd,delta);assert new not in W
  k,oldw,_,_=list(arms0(n))[0];assert oldw==wd
  old=W[wd][ks[0]]
  changes.append(dict(actor_id=n,armament=k,weapon=wd,trial=new,original=ks[0],scope='Enemy Vehicle excluding Air, Water, Infantry, Structure. No changes to Shield, allies, neutral, percentage or other weapons.',delta='|'.join('%s %s to %d'%(a,old['Versus'][a],b)for a,b in delta.items()),untouched='|'.join(v['Weapon'] for key,v in TT[n].items() if key.startswith('Armament') and key!=k),risk='Enabled nonexclusive armor classes can combine a changed row with an unchanged row. Rank can scale base weapon. Retest explicit upgrades separately.'))
  if n in R0:
   root=D/'td-rifle-02-flat'
   team='GDI' if n==rifles[0]else'Nod'
   ip=loc+team+'/yaml/infantry.yaml';wp=loc+team+'/yaml/weapons.yaml'
   s=revise(n,team,'flat')[ip]
   assert s.count(wd+'_t02')==1
   a=mc.read(root/'before'/ip);b=mc.read(root/'before'/wp)
   t=mc.canon(b).decode('utf8')
   assert t.count('\n'+wd+':\n')==1
   stuff[ip]=(a,mc.eol_like(a,s.replace(wd+'_t02',new)))
   stuff[wp]=(b,mc.eol_like(b,t.replace('\n'+wd+':\n','\n'+new+':\n'+encode_node(want)+'\n'+wd+':\n')))
  else:
   root=D/'escort-armor-01'
   ip=A[n]['__source'].split(':')[0];wp=ip.replace('vehicles.yaml','weapons.yaml')
   for path in [ip,wp]:
    stuff[path]=tuple(mc.read(root/phase/path)for phase in ('before','after'))
  reg=jload(root/'receipt.json')['files']
  for path in [ip,wp]:
   a,b=stuff[path]
   assert mc.h(a)==reg[path]['before'] and mc.canon(a)==mc.canon(mc.baseline(path))
   if n in S0:assert mc.h(b)==reg[path]['after']
 assert len(stuff)==len(md)*2
 for p,(a,b) in stuff.items():
  for phase,blob in [('before',a),('after',b)]:mc.save_copy(q,phase,p,blob)
  files[p]=dict(before=mc.h(a),after=mc.h(b))
  diff=difflib.diff_bytes(difflib.unified_diff,mc.canon(a).splitlines(True),mc.canon(b).splitlines(True),('a/'+p).encode(),('b/'+p).encode())
  patch+=b''.join(line if line.endswith(b'\n')else line+b'\n\\ No newline at end of file\n'for line in diff)
 if name==parts[-1]:assert patch==b''.join(mc.read(D/a/'change.patch')for a in parts[:2])
 strict(q/'change.patch',patch)
 for phase,extra in [('before',[]),('after',['--reverse'])]:
  subprocess.run(['git','--no-optional-locks','-C',str(q/phase),'apply','--check','--whitespace=error',*extra,str(q/'change.patch')],check=True,capture_output=True)
 strict(q/'deltas.csv',encode(changes))
 strict(q/'receipt.json',jsonb(dict(files=files,head=mc.expect[1],source_zip=mc.expect[2],patch=mc.h(patch),forward=True,reverse=True,scope='Frozen stock. Isolated trial, no transfer. Original TD garrison, E1, upgrades, other consumers and building damage retained. Two scout copies byte-identical to escort-armor-01 for selected actors. No Recon or Wolverine change.',actors=list(md),approved_for_intake=False)))
 print(name,'reversible',mc.h(patch),len(patch))
def verify(name):
 md=config(name);q=D/name;rs,log=resolve(name,md,(),[w+s for w,_,s in md.values()])
 ts,allmasks=validmask()
 ts+= [t|{'Shielded'} for t in ts]
 cols=[]
 for n,(wd,delta,suf)in md.items():
  new=wd+suf;k=list(arms0(n))[0][0]
  assert log['actor_changes'][n]=={'/'+k+'/Weapon':[wd,new]}
  a=copy.deepcopy(TT[n]);a[k]['Weapon']=new
  assert {c.key:flat(c)for c in rs.resolve(n).children}==a,(n,'unrelated delta')
  want,ks=projection(n,wd,delta);actual=log['additions'][new]
  assert actual==want and list(actual)==list(want),(n,[k for k in set(actual)|set(want)if actual.get(k)!=want.get(k)])
  stock=W[wd];assert [k for k in stock if k.startswith('Warhead')]==[k for k in actual if k.startswith('Warhead')and k not in ks[1:]]
  old=stock[ks[0]]
  for rel,t in itertools.product(['Enemy','Ally','Neutral'],ts):
   impacted=lambda x:rel in tag(x['ValidRelationships'])and bool(good(x,t))
   hits=[k for k in ks if impacted(actual[k])]
   assert len(hits)==int(impacted(old)),(n,t,rel,hits)
   changed=rel=='Enemy'and 'Vehicle'in t and not t&{'Air','Structure','Water','Infantry'}
   assert (hits==[ks[-1]])==changed
   if hits:
    v=actual[hits[0]]
    expect=dict(old['Versus']);expect.update({p:str(x)for p,x in delta.items()}if changed else{})
    assert v['Versus']==expect
    for item,val in old.items():
     if item not in ('ValidTargets','InvalidTargets','ValidRelationships','Versus'):assert v[item]==val
   cols.append(dict(actor=n,tags=','.join(sorted(t)),relation=rel,branch=''.join(hits),changed=changed,stock_hit=int(impacted(old))))
 log['guards']=dict(active_targetable_traits=allmasks,combinations=len(cols),impacts=sum(x['stock_hit']for x in cols),changed_branches=sum(x['changed']for x in cols),projection='Every concrete Targetable with Vehicle/Infantry/Structure includes Ground/Air/Water. Exhaust all such unions plus presence/absence of Shielded and three relationships. Exactly one impact where original hit; otherwise zero. Shield row and percentages unchanged. Simultaneous non-Shield class armors still combine at runtime. Position of non-damage effects unchanged.',limits='No native or match claim. Confirm actual art, conditional weapons, upgrade crossings, garrison and mixed-armor exposure before use.')
 strict(q/'masks.csv',encode(cols));emit(name,log)
 print(name,len(cols),lp.hashfile(q/'resolved.json'))
if __name__=='__main__':
 if 'build'in sys.argv:
  for name in parts:build(name)
 for name in sys.argv[1:]:
  if name in parts:verify(name)
