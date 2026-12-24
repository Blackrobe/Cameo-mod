from teams05 import *
from wave3_buffer import guard
import inspect
origin=D.parent/'foreman/field1340';dest=D/'combined-07';human=D/'combined-07-human'
an='scrin_annihilator_tripod';reap='scrin_reaper_tripod';dis='ts_gdi_disruptor';hover='ts_gdi_hovermlrs';fal='ts_gdi_falconenforcer';pit='ts_gdi_pitbull'
teams={k:('scrin',t)for k,t in {'ann':{an:1,w:1},'reap':{reap:1},'dev':{dv:2,w:1},'annbz':{an:1,bz:4},'annrav':{an:1,'scrin_ravager':1},'ann3':{an:1,d:3}}.items()}
teams.update({k:('ts_gdi',t)for k,t in {'heavy':{dis:1,li:5},'line':{fal:2,li:3},'armor':{tit:2,hover:1,li:2},'laser':{dis:1,pit:1,li:2},'duo':{dis:1,disc:2},'troops':{fal:1,tit:1,li:6},'combined':{fal:1,hover:1,pit:2},'mixed':{dis:1,li:2,disc:1},'direct':{dis:1,pit:1,li:1},'scout':{tit:1,pit:2,fal:1},'two':{dis:1,'ts_gdi_riottrooper':1}}.items()})
mc.sources={f:{n:r[n]['producers'].split('|')[-1] if 'producers'in r[n] else sorted(producers(n,f))[-1] for k,(g,t) in teams.items() if g==f for n in t} for f in ['ts_gdi','scrin']}
text=inspect.getsource(collection)
import builtins
builtins.exec(text[:text.index(' mc.sources=')]+text[text.index(' mc.camps='):].replace("'08361','35a13','93bbb','fccce','f34ac','9a2b3'","'08361','35a13'").replace('==12','==4'),globals())
if __name__=='__main__':collection()
