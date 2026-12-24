from teams07 import *
sets=[(a,b)for b in ('heavy','line')for a in ('ann','reap','dev')]
teams={k:v for k,v in teams.items()if any(k in ab for ab in sets)}
collection.__globals__['teams']=teams
objectives={b:'Hold the opposing formation fixed. At 3000 compare Annihilator with Walker, single Reaper and two dry Devourers with Walker. Judge HP by actor and force. No solo price inference.'for a,b in sets}
sp=[(n,[],[],[],'')for _,t in teams.values()for n in t]
assert not guard(sp)
src=inspect.getsource(write)
src=src[:src.index(' for i in [0,8,16]')]+src[src.index(' dest.mkdir'):]
src=src[:src.index(' assert all(v[\'native_ai\']')].replace('==36','==24').replace('First 24 hold the tank and opposition fixed while replacing five Buzzers with four Disintegrators.','Compare three 3000-credit alternatives against two fixed TS GDI attacks.').replace('Compare screen losses and residual tank HP.', 'Compare screen losses and residual assault HP.')
builtins.exec(src,globals())
write()
guard(sp,dest)
cases=jload(dest/'teams.json')['cases']
for i in (0,12):
 for j in range(i,i+4):
  assert cases[j]['b']==cases[j+4]['b']==cases[j+8]['b'] and all(cases[k]['spend_a']==3000 for k in (j,j+4,j+8))
print(lp.hashfile(dest/'teams.json'))
