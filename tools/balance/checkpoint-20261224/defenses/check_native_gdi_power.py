import importlib.util,pathlib,sys
p=pathlib.Path(__file__).resolve().parent/'powered_asset_native_gdi.py'
s=importlib.util.spec_from_file_location('native',p)
m=importlib.util.module_from_spec(s)
s.loader.exec_module(m)
m.base.expected=['td_gdi','td_nod']
for case in [
    ['td_gdi_guardtower',4,'td_nod_minigunner',16,4,1,'fixed','inf','td_gdi_barracks',25,20],
    ['td_gdi_advancedguardtower',3,'A10',2,12,-1,'fixed','air','td_gdi_barracks',80,20],
]:
    lua=m.render_native([case])
    assert 'Actor.Create("NUKE"' in lua and 'scrin_reactor' not in lua
    assert 'provided~=#plants*125' in lua and 'drained~=requiredPower' in lua
    assert 'GDI_POWER_END ' in lua and 'p.PowerState~="Normal"' in lua
    assert 'GDI_POWER ' in lua and 'FACTION_OK ' in lua
print('two native-power Lua fixture renders passed')
