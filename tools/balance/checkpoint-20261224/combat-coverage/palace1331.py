from pathlib import Path
import hashlib,json,subprocess,re
D=Path.cwd();e=D.parent/'economy';p=next(e.glob('*probe*0625Z'));q=D/'ornistrike-03'
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
j=json.loads((p/'proof.json').read_bytes());rt=Path(j['runtime']);pr=next(e.glob('ornistrike03-runtime-proof*json'))
assert h(pr)==j['runtime_proof_sha256']and j['status']=='ok'and j['exit_code']==0 and not j['exceptions'] and not list(p.rglob('exception*'))
r=json.loads((q/'receipt.json').read_bytes())
assert h(q/'change.patch')==r['patch']
for k,v in r['files'].items():
 assert h(rt/k)==h(q/'after'/k)==v['after']and h(q/'before'/k)==v['before']
 if k.endswith('aircraft.yaml'):
  def ordinary(stage):return re.search(r'(?ms)^atreides_ornithopter:\n(?:\t[^\n]*\n)+',(q/stage/k).read_text()).group()
  assert ordinary('before')==ordinary('after')and 'Buildable:'in ordinary('before')
for stage,args in [('before',[]),('after',['--reverse'])]:
 subprocess.run(['git','--no-optional-locks','-C',str(q/stage),'apply','--check',*args,str(q/'change.patch')],check=True)
lua,=(p/'games').rglob('palace_probe.lua')
for a,b in [('map.yaml','map'),('rules.yaml','rules'),(lua.name,'lua')]:assert h(lua.parent/a)==j[b+'_sha256']
assert lua.read_text().count('palace.TargetAirstrike(')==2
log=Path(j['logs'])/'lua.log';s=log.read_text()
assert 'faction=atreides bot=false sideB=Multi1 faction=harkonnen bot=false'in s and 'seats_empty=true'in s and 'power-gate passed supply=300 drain=200 state=Normal'in s
def ids(event):
 a=re.findall(r'\] '+event+r' index=(\d+) actor_key=Actor \((\w+) (\d+)',s)
 assert len(a)==3 and {x[0]for x in a}==set('123')and len({x[2]for x in a})==3
 return sorted(a)
a=ids('fremen-produced');b=ids('clean-plane');c=ids('intercept-plane')
assert a==ids('fremen-verified')and b==ids('clean-plane-passed-target')==ids('clean-plane-exited')and c==ids('interceptor-shotdown')
assert len({x[2]for x in a+b+c})==9 and all(x[1]=='atreides_ornithopter_bomber'for x in b+c)
assert all('near_target=false'in x for x in s.splitlines()if 'interceptor-shotdown'in x)
assert 'shot_down_before_target=3'in s and 'target_hp_before=200000 target_hp_after=170253'in s and s.count('camera-cleanup-result count=0')==2 and 'result success=true'in s
out=dict(decision='retain scoped repair for local intake only',patch=r['patch'],files=r['files'],proof=h(p/'proof.json'),runtime=h(pr),log=h(log),lua=h(lua),ordinary_unchanged=True,fremen=a,clean=b,down=c,loss=29747,limits='Forced TargetAirstrike twice. No natural cooldown, paid tech, visual or balance credit.')
with open('palace-0625-verified.json','x')as f:json.dump(out,f,indent=2)
print(h(Path('palace-0625-verified.json')))
