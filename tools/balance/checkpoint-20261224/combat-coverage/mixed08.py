from cab08 import *
from wave3_buffer import guard
sets=[(a,b)for b in ('rockets','light')for a in ('pair','advanced')]+[('screened',b)for b in ('armor','war','anti','swarm')]
teams={k:v for k,v in teams.items()if any(k in ab for ab in sets)}
collection.__globals__['teams']=teams
objectives={b:'Track Reaper and Ascended as launcher support, account for front Devout losses. Compare armor-only against same tank with screen, no assumed solo role.'for a,b in sets}
sp=[(n,[],[],[],'')for _,t in teams.values()for n in t]
assert not guard(sp)
src=inspect.getsource(write)
src=src[:src.index(' for i in [0,8,16]')]+src[src.index(' dest.mkdir'):]
src=src[:src.index(' assert all(v[\'native_ai\']')].replace('==36','==32').replace('First 24 hold the tank and opposition fixed while replacing five Buzzers with four Disintegrators.','Native stock combat profiles only. Compare two Reapers with Devout and Ascended. Keep each member distinct.').replace('Compare screen losses and residual tank HP.', 'Compare screen losses and residual launcher HP.').replace('human.mkdir(exist_ok=True)','pass')
builtins.exec(src,globals())
write()
guard(sp,dest)
cases=jload(dest/'teams.json')['cases']
for j in (0,8):
 for i in range(j,j+4):assert cases[i]['b']==cases[i+4]['b']
assert all(c['a'][0]['id']==dev for c in cases if c['package']in ('advanced','screened'))
print(lp.hashfile(dest/'teams.json'))
