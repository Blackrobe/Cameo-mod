"""Recompute each mixed case from the private plan and native Lua receipts. No driver imports or execution."""
from actor_subset import *
from collections import Counter,defaultdict
import json,re,sys
def payload(x):
 if isinstance(x,list):return '{'+','.join(payload(z)for z in x)+'}'
 if isinstance(x,dict):return '{'+','.join('['+json.dumps(k)+']='+payload(x[k])for k in sorted(x))+'}'
 assert isinstance(x,(str,int));return json.dumps(x)
def verify(kind,root,folder,rules='d9bca9e2fa09800d'):
 game=R/root;params=jload(game/'setup.json');status=jload(game/'receipt.json');ctx=jload(game/'field-summary.json')
 assert status['status']=='ok'and status['exit_code']==0
 for field in ['rules_hash','dll_hash','plan_sha256','seed']:assert params[field]==ctx[field]
 assert params['rules_hash']==rules and params['dll_hash']=='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9'and params['rooms']==1
 plan=D/folder;assert all(lp.hashfile(plan/name)==sha for name,sha in ctx['input_hashes'].items())
 mp=game/'variants/cameo_unit_arena';assert all(lp.hashfile(mp/name)==sha for name,sha in params['map_hashes'].items())
 assert hashlib.sha256(json.dumps(jload(game/'fixtures.json'),sort_keys=True,separators=(',',':')).encode()).hexdigest()==params['fixtures_sha256']
 tests=mp/'test.lua';lua=tests.read_text(encoding='utf-8-sig')
 role={'default':'Defend','scrin_buzzers':'AttackAnything'}if kind=='human'else'AttackAnything'
 assert 'local target_stance = '+payload(role) in lua.splitlines() and ctx['applied_stance']==role
 for q in ['u.Stop()','u.Destroy()','Map.ActorsInWorld','if u.Stance ~= "HoldFire"','spec.id, true','Trigger.AfterDelay(1, function()','e.actor.AttackMove(CPos.New(case.b[1].x, 48))','e.actor.AttackMove(CPos.New(case.a[1].x, 48))']:assert q in lua,q
 assert lua.index('u.Stop()')<lua.index('u.Destroy()')
 cases=jload(plan/'teams.json')['cases'];assert ctx['cases']==len(cases)
 locks=(mp/'map.yaml').read_text(encoding='utf-8-sig')
 expected=[dict(c,mode='direct'if c['gap']==4 else'adverse')for c in cases]
 assert 'local cases = '+payload(expected)in lua.splitlines()
 logfile=Path(status['support'])/'Logs/lua.log';assert logfile.resolve().is_relative_to(game.resolve())and lp.hashfile(logfile)==status['lua_sha256']
 lines=logfile.read_text(encoding='utf-8-sig').splitlines()
 i=0
 def pop(key):
  nonlocal i
  line=lines[i];i+=1
  assert line.startswith(key+' '),(i,line,key)
  return line.split(' ',1)[1].split(',')
 def need(key,*facts):
  actual=pop(key);assert actual==list(map(str,facts)),(i,key,actual,facts)
 def clean(n,last):
  j,u,v,a,b=map(int,pop('BATCH_CLEAN'))
  assert j==n and v-u==5 and u>last and a==b==0
  return v
 last=0;units=[];groups=[];rows=[];deaths=hits=0
 for idx,c in enumerate(cases,1):
  assert idx==c['round']and c['cap_ticks']==1750 and c['orientation']in [1,-1] and c['gap']in [4,12]
  last=clean(idx,last);need('OWNER_OK',idx,c['owner_a'],c['owner_b'])
  need('BATCH_INIT',idx,len(c['a']),c['hp_a'],len(c['b']),c['hp_b'],0,0)
  own={q:'Arena'+q+'_'+c['owner_'+q.lower()]for q in 'AB'}
  v={};first={};fallen={};ratio={}
  for s,other in [('A','B'),('B','A')]:
   name=own[s];f=c['owner_'+s.lower()]
   block=locks.split('PlayerReference@'+name+':',1)[1].split('PlayerReference@',1)[0]
   assert 'Faction: '+f+'\n'in block and 'LockFaction: True'in block and own[other]in spl(re.search(r'Enemies: ([^\n]+)',block).group(1))
   specs=c[s.lower()]
   assert sum(z['hp']for z in specs)==c['hp_'+s.lower()]and sum(z['cost']for z in specs)==c['spend_'+s.lower()]
   for k,z in enumerate(specs,1):
    n=z['id'];h=z['hp'];cost=z['cost']
    assert f in fits(n)and int(A[n]['Health']['HP'])==h and price(n)==cost and attrs(n)['ai']=='AttackAnything'
    applied=(role.get(n,role['default']) if kind=='human'else role)
    if kind=='human':assert attrs(n)['human']==applied
    need('UNIT_INIT',idx,s,k,n,name,f,h,h,h,z['x'],z['y'],z['facing'],z['x']*1024+512,z['y']*1024+512)
    need('STANCE_NATIVE',idx,s,k,n,'AttackAnything');need('STANCE_APPLIED',idx,s,k,n,applied)
    v[s,k]=dict(round=idx,mode=kind,side=s,index=k,actor_id=n,owner=f,hp=h,last=h,cost=cost,hurt=0,lost=0,first_loss_tick='',last_damage_tick=-1,net_declines=0,observed_recovery=0)
  assert abs(c['spend_a']-c['spend_b'])*20<=min(c['spend_a'],c['spend_b'])
  t0=-1
  while lines[i].startswith('UNIT_DAMAGE '):
   a,s,k,n,t,before,after=pop('UNIT_DAMAGE');e=v[s,int(k)]
   t=int(t);before=int(before);after=int(after)
   assert int(a)==idx and n==e['actor_id'] and t>=t0 and 0<=after<before<=e['hp']and e['last']>0 and t>e['last_damage_tick']and before>=e['last']
   t0=t;first.setdefault(s,t);hits+=1
   if not e['hurt']:e['first_damage_tick']=t
   e['hurt']+=1;e['last_damage_tick']=t;e['net_declines']+=before-after;e['observed_recovery']+=before-e['last'];e['last']=after
   if not after:
    need('UNIT_DEATH',idx,s,k,n,t,before);fallen.setdefault(s,t);deaths+=1;e['lost']=1;e['first_loss_tick']=t
  totals={}
  for s in 'AB':
   team=[t for (q,k),t in v.items()if q==s];gg=defaultdict(list)
   for e in team:
    a,q,k,n,alive,h,hmax,cost=pop('UNIT_END');h=int(h)
    assert (int(a),q,int(k),n,int(alive),int(hmax),int(cost))==(idx,s,e['index'],e['actor_id'],1-e['lost'],e['hp'],e['cost'])
    assert e['last']<=h<=e['hp']and (h==0)==bool(e['lost'])
    e['observed_recovery']+=h-e['last'];e['last']=h
    assert e['hp']-h==e['net_declines']-e['observed_recovery']
    e.setdefault('first_damage_tick','')
    gg[n].append(e);units.append(e)
   for _ in range(len(gg)):
    a,q,n,cnt,alive,h,h0,cost,owner=pop('GROUP_END')
    gr=gg.pop(n);sumfield=lambda f:sum(e[f]for e in gr)
    assert (int(a),q,int(cnt),int(alive),int(h),int(h0),int(cost),owner)==(idx,s,len(gr),len(gr)-sumfield('lost'),sumfield('last'),sumfield('hp'),sumfield('cost'),own[s])
    groups.append(dict(round=idx,mode=kind,package=c['package'],profile=c['profile'],side=s,actor_id=n,count=cnt,alive=alive,hp=h,hp0=h0,spend=cost,pct=round(int(h)*100/int(h0),4),first_damage=min((e['first_damage_tick']for e in gr if e['hurt']),default=''),first_death=min((e['first_loss_tick']for e in gr if e['lost']),default='')))
   assert not gg
   totals[s]=(sum(1-t['lost']for t in team),sum(t['last']for t in team))
   ratio[s]=round(100*sum(e['cost']*e['last']/e['hp']for e in team)/sum(e['cost']for e in team),4)
  num,term,cap,t,na,nb=pop('TRACE_FINAL_STATUS');t=int(t);assert int(num)==idx and int(cap)==1750 and t0<=t<=1750
  assert (int(na),int(nb))==(totals['A'][0],totals['B'][0])
  assert (term=='END'and min(int(na),int(nb))==0)or (term=='TIMEOUT'and t==1750 and min(int(na),int(nb))>0)
  need('BATCH_END',idx,t,*totals['A'],*totals['B'],first.get('A',-1),first.get('B',-1),fallen.get('A',-1),fallen.get('B',-1))
  rows.append(dict(round=idx,mode=kind,package=c['package'],profile=c['profile'],gap=c['gap'],orientation=c['orientation'],a=c['spend_a'],b=c['spend_b'],ticks=t,winner='unresolved'if term!='END'else'A'if int(na)else'B'if int(nb)else'draw',alive_a=na,alive_b=nb,hp_a=totals['A'][1],hp_b=totals['B'][1],weighted_a=ratio['A'],weighted_b=ratio['B'],first_a=first.get('A',-1),first_b=first.get('B',-1),lost_a=fallen.get('A',-1),lost_b=fallen.get('B',-1)))
 clean(len(cases)+1,last);assert i==len(lines)
 assert (hits,deaths,len(units),len(units))==(ctx['damage_events'],ctx['death_events'],ctx['native_stance_units'],ctx['unit_indices'])
 meta=dict(files={str(x.resolve().relative_to(D.parent.resolve()).as_posix()):lp.hashfile(x)for x in [logfile,game/'setup.json',game/'receipt.json',game/'field-summary.json',game/'fixtures.json',mp/'map.yaml',tests,plan/'teams.json']},mapsha=params['map_hashes']['map.yaml'],rules=params['rules_hash'],dll=params['dll_hash'],seed=params['seed'],stance=role,units=len(units),cases=len(cases),hits=hits,deaths=deaths,clean=len(cases)+1)
 return rows,units,groups,meta
def compare(num,normal,human,freeze=False):
 path=D/f'combined-{num:02}';dest=D/f'mixed-proof-{num:02}'
 packs=[verify('ai',normal,path.name),verify('human',human,path.name+'-human')]
 a,b=packs
 assert all(a[-1][f]==b[-1][f]for f in ['mapsha','rules','dll','seed'])
 assert jload(path/'teams.json')['cases'][:len(b[0])]==jload(D/(path.name+'-human')/'teams.json')['cases']
 print('checked',[(z[-1]['stance'],z[-1]['units'],z[-1]['cases'])for z in packs])
 goals=defaultdict(list)
 for x in a[0]+b[0]:goals[x['mode'],x['package'],x['profile']].append(x)
 for k,rows in goals.items():
  assert len(rows)==4 and {(x['gap'],x['orientation'])for x in rows}=={(g,d)for g in [4,12]for d in [1,-1]}
  print(k,sum(x['winner']=='A'for x in rows),min(x['weighted_a']or x['weighted_b']for x in rows))
 if freeze:
  dest.mkdir(exist_ok=True)
  for i,k in enumerate(['cases','units','groups']):strict(dest/(k+'.csv'),encode(a[i]+b[i]))
  proof=dict(ai=a[-1],human=b[-1],outcome_match=sum(x['winner']==y['winner']for x,y in zip(a[0],b[0])),first_difference=next((x['round']for x,y in zip(a[0],b[0])if any(x[k]!=y[k]for k in x if k!='mode')),None),outputs={f:lp.hashfile(dest/f)for f in ['cases.csv','groups.csv','units.csv']},limit='Human stance treatment on native AI seats is not human play. Mixed teams change multiple counts. No per-attacker attribution or ordinary build credit. Same seed, roster and plan prefix, not independent trials after divergence.')
  strict(dest/'proof.json',jsonb(proof));print(lp.hashfile(dest/'proof.json'))
 return packs
if __name__=='__main__':compare(4,'combined-04-field-seed-880604','combined-04-human-seed-880604','save'in sys.argv)
