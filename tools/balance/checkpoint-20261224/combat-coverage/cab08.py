from teams05 import *
import inspect,builtins
origin=D.parent/'foreman/field1345';dest=D/'combined-08'
reap='cabal_cyborgreaper';asc='cabal_ascended';dev='cabal_devout';mg='td_gdi_minigunner';tank='td_gdi_battletank';rocket='td_gdi_rocketsoldier'
teams={k:('cabal',v) for k,v in {'pair':{reap:2},'advanced':{asc:1,dev:1},'screened':{reap:1,dev:1},'asc3':{asc:3},'asc2':{asc:2}}.items()}
teams.update({k:('td_gdi',v) for k,v in {'armor':{tank:2},'screen':{tank:1,mg:12},'rifles':{tank:1,mg:11},'rifle9':{tank:1,mg:9},'rockets':{tank:1,rocket:2},'six':{tank:1,mg:6},'mix':{tank:1,mg:4,rocket:1},'mixed':{tank:1,mg:8,rocket:1}}.items()})
mc.sources={'cabal':{v:'cabal_cyborgfactory'for v in [reap,dev,asc]},'td_gdi':{tank:'td_gdi_weaponsfactory',mg:'td_gdi_barracks',rocket:'td_gdi_barracks'}}
teams.update({'scrin':('scrin',{dv:1,d:4,bz:3}),'anti':('scrin',{dv:1,d:8}),'light':('scrin',{dv:1,d:7}),'swarm':('scrin',{dv:1,bz:10}),'war':('scrin',{dv:2})})
mc.sources['scrin']={dv:'scrin_warp_gate',d:'scrin_portal',bz:'scrin_portal'}
uids={x['uid']for x in readcsv(origin/'sides.csv')if x['faction']in mc.sources}
text=inspect.getsource(collection)
text=text[:text.index(' mc.sources=')]+text[text.index(' mc.camps='):]
text=text[:text.index('if v[\'uid\'].startswith')]+"""if v['uid']in uids];mc.meta=jload(origin/'match-index.json')
 assert """+text[text.index('all(lp.hashfile(origin'): ]
builtins.exec(text,globals())
builtins.exec(inspect.getsource(mc.signals).replace("if f=='cabal':","if f=='cabal' and C in actors and ready[C] and ready['cabal_promotion_ascended'] and ready['cabal_promotion_devout'] and ready['cabal_promotion_devout'][0]<ready['cabal_promotion_ascended'][0]<ready[C][0]:"),mc.__dict__)
if __name__=='__main__':collection()
