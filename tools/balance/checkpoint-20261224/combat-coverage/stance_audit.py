"""Arena Defend is an order treatment, not a statement about default acquisition."""
from decisionio import *
import functools
from ledger import encode
from collections import Counter,defaultdict
out=D/'stance-01'
tags=['w2-p-%02d'%j+('-prefix'if j in [3,7]else '')for j in range(12)if j!=9]+['army-lean-00','army-lean-01','army-lean-03','army-lean-04','calibration-01-base','corrino-01-pair']
r={x['actor_id']:x for x in readcsv(D/'actors.csv')}
def attrs(n):
 x=r[n];a=A[n];t=traits(n)
 assert 'AutoTarget'in t or not any(k.startswith('AutoTarget@')for k in a)
 at='AutoTarget'in t
 human=field(a,'AutoTarget','InitialStance','Defend')if at else 'absent'
 bot=field(a,'AutoTarget','InitialStanceAI','AttackAnything')if at else 'absent'
 actual='Defend'if at else 'absent'
 scan=float(field(a,'AutoTarget','ScanRadius','-1'))
 loc=field(a,'AutoTarget','AllowMovement','true').lower()=='true'and bool({'Mobile','Aircraft'}&t)
 rng=float(x.get('range')or 0)
 flags=[]
 if not at:flags+=['no_autotarget']
 if at and bot!=actual and bot!='AttackAnything':flags+=['fire_policy']
 if at and human=='HoldFire':flags+=['human_hold_fire']
 if at and human=='AttackAnything':flags+=['human_pursuit_or_mask']
 if bot=='AttackAnything'and loc and scan>rng>0:flags+=['explicit_scan_exceeds_proxy_range']
 if 0<rng<=2 or n in {'corrino_sardaukar_berserker','corrino_sardaukar_sword'}:flags+=['close_or_contact']
 if x['kind']=='air':flags+=['air_movement']
 if x['job']=='suicide':flags+=['contact_payload']
 if field(a,'AutoTarget','RequiresCondition'):flags+=['conditional']
 def masks(k):return set(spl(field(a,'AutoTargetPriority@'+k,'ValidTargets')))
 m1,m2=masks('DEFAULT'),masks('ATTACKANYTHING')
 affected=any('stance-attackanything'in str(v)for k,v in a.items()if k.startswith('AutoTargetPriority'))
 added=sorted(m2-m1)if affected else []
 if set(added)-{'Ground','Structure'}:flags+=['additional_target_classes']
 return dict(actor_id=n,category=x['class'],job=x['job'],kind=x['kind'],ai=bot,human=human,arena=actual,ai_changed=int(bot!=actual),human_changed=int(human!=actual),ai_pursuit_suppressed=int(bot=='AttackAnything'and loc),ai_gate=field(a,'AutoTarget','RequiresCondition'),explicit_scan=scan if scan>0 else '',range_proxy=rng,priority_depends_on_stance=int(affected),added_priority_targets='|'.join(added),contact_flags='|'.join(flags),source=A[n]['__source'])
def aggregate(seq,v):
 vals=[v[n]for n in seq]
 return dict(ids=len(vals),ai_different=sum(x['ai_changed']for x in vals),human_different=sum(x['human_changed']for x in vals),ai_attack=sum(x['ai']=='AttackAnything'for x in vals),ai_defend=sum(x['ai']=='Defend'for x in vals),ai_return=sum(x['ai']=='ReturnFire'for x in vals),human_attack=sum(x['human']=='AttackAnything'for x in vals),human_defend=sum(x['human']=='Defend'for x in vals),human_hold=sum(x['human']=='HoldFire'for x in vals),no_auto=sum(x['arena']=='absent'for x in vals),scan_margin=sum('explicit_scan_exceeds_proxy_range'in x['contact_flags']for x in vals),short_range=sum('close_or_contact'in x['contact_flags']for x in vals),priority_modes=sum(x['priority_depends_on_stance']for x in vals))
def measured(ts):
 groups=[];sources={};seen=set()
 for tag in ts:
  for x in read_bundle(tag):
   if x['revision']!='base' or x['role']=='control':continue
   key=(x['raw_sha256'],x['rounds']);assert key not in seen;seen.add(key)
   groups.append(dict(x,tag=tag))
  paths={x['map']for x in readcsv(G/tag/'rounds.csv')if x['revision']=='base'}
  for p in paths:
   path=D.parent/p/'variants'/lp.ab.arena.VARIANT/'test.lua'
   lua=path.read_text(encoding='utf-8-sig')
   for side in ['left','right']:
    assert ('ipairs('+side+') do if not u.IsDead and u.HasProperty("Stance") then u.Stance="Defend"')in lua,p
    assert ('ipairs('+side+') do if not u.IsDead then u.AttackMove(')in lua,p
   sources[p]={'test_lua':lp.hashfile(path),'index':lp.hashfile(G/tag/'index.json'),'tag':tag}
 return groups,sources
def report():
 out.mkdir(exist_ok=True);v={n:attrs(n)for n in sorted(r)}
 subjects=set(fighters);stats=[]
 def group(name,ns):stats.append(dict(group=name,**aggregate(sorted(set(ns)),v)))
 for c in sorted({x['class']for x in r.values()}):group('roster/'+c,[n for n,x in r.items()if x['class']==c])
 for family in ('army_','cabal_'):group('combat/'+family,[n for n in subjects if n.startswith(family)])
 for k in ('job','kind'):
  for val in sorted({r[n][k]for n in subjects}):group(k+'/'+val,[n for n in subjects if r[n][k]==val])
 groups,src=measured(tags)
 where=defaultdict(lambda:{'subject':0,'opponent':0,'timeouts':0,'zero_hit':0,'late':0});obs=[]
 for g in groups:
  a,b=g['actor_id'],g['opponent'];cnt=int(g['cases']);assert cnt==4
  reasons=[]
  for n,side,first in [(a,'subject','first_out'),(b,'opponent','first_in')]:
   o=where[n];o[side]+=cnt;o['timeouts']+=int(g['timeouts'])
   firsts=[int(i)for i in g[first].split(',')];assert len(firsts)==cnt
   o['zero_hit']+=firsts.count(-1)
   o['late']+=sum(i>=200 for i in firsts)
   has=bool(v[n]['contact_flags'])
   if (has and (int(g['timeouts']) or max(firsts)>=200 or min(firsts)<0))or('close_or_contact'in v[n]['contact_flags']):reasons.append(side)
  obs.append(dict(tag=g['tag'],subject=a,opponent=b,role=g['role'],cases=cnt,timeouts=int(g['timeouts']),ai_affected='|'.join(k for k,n in [('subject',a),('opponent',b)]if v[n]['ai_changed']),human_affected='|'.join(k for k,n in [('subject',a),('opponent',b)]if v[n]['human_changed']),contact_review='|'.join(reasons),subject_first_damage_to_enemy=g['first_out'],opponent_first_damage_to_enemy=g['first_in'],rounds=g['rounds'],raw_sha256=g['raw_sha256']))
 for n in v:v[n].update(where[n])
 for k,keyset in [('verified_defend_baseline',groups),('wave2_confirmed_primary',[x for x in groups if x['tag'].startswith('w2')]),('calibration01',[x for x in groups if x['tag'].startswith('calibration')]),('wave2_primary_plan',readcsv(D/'wave2-primary.csv')),('wave2_confirmation_plan',readcsv(D/'wave2-confirmation.csv'))]:
  for name,side in [('subjects','actor_id'),('opponents','opponent')]:group(k+'/'+name,[x[side]for x in keyset if x['role']!='control'])
 for k in ('subject','opponent'):group('observed_contacts/'+k,[x[k]for x in obs if k in x['contact_review']])
 assert len(subjects)==798 and len(r)==2205
 hashes={}
 for f,rows in [('roster.csv',list(v.values())),('summary.csv',stats),('pair-exposure.csv',obs)]:
  strict(out/f,encode(rows));hashes[f]=lp.hashfile(out/f)
 summary=dict(sha256=hashes,baseline=acq['hash'],n_aggressive_ai=sum(q['ai_changed']for n,q in v.items()if n in subjects),tested_baseline_unmirrored=len(groups)*4,sources=src,branches={k:dict(Counter(i[k]for i in obs))for k in ('ai_affected','human_affected','contact_review')},scope='Exact baseline Defend order exposure, not a failure count. Excludes controls, candidate repeats, held terrain tails, Apache leaves and unverified pilots. Both single-unit mirrors and matched-package baselines may have separate roles. Zero hit and late refer to recorded enemy HP loss, not guaranteed shot attribution. Range proxy is unmodified ledger. Flags can overlap.')
 strict(out/'sources.json',jsonb(summary))
 for z in stats:
  if z['group'].split('/')[0] in ['verified_defend_baseline','wave2_confirmed_primary','wave2_primary_plan','wave2_confirmation_plan','combat','roster','calibration01']and z['ids']>0:
   print(z['group'],*(z[k]for k in ['ids','ai_different','human_different','scan_margin','short_range']))
 print(len(obs),summary['branches'])
if __name__=='__main__':report()
