"""Compare complete fixed-defense batch against private lean DEV copies."""
from pathlib import Path
import json,hashlib,re
p=Path(__file__).resolve().parent
names=['full-b0','full-b0-lean','full-b0-empty']
rows={}
for name in names:
    root=p/name
    driver=json.loads((root/'driver-receipt.json').read_text(encoding='utf-8-sig'))
    setup=json.loads((root/'setup.json').read_text(encoding='utf-8-sig'))
    receipt=json.loads((root/'receipt.json').read_text(encoding='utf-8-sig'))
    fixtures=json.loads((root/'fixtures.json').read_text(encoding='utf-8-sig'))
    actor=json.loads((root/'actor_receipts.json').read_text(encoding='utf-8-sig'))
    lua=(root/'variants'/'cameo_unit_arena'/'test.lua').read_bytes()
    perf=(Path(receipt['support'])/'Logs'/'perf.log').read_text(encoding='utf-8-sig')
    section=perf.split('LoadMaps',1)[1].split('\n          Map',1)[0]
    total=re.findall(r'^\s*(\d+) ms\s*-+',section,re.M)
    normalized=[{k:r[k] for k in ('actor_id','opponent','role','count','enemy_count','gap','orientation','seed','result')
                 if k in r} for r in actor]
    rows[name]=dict(driver=driver,setup=setup,fixtures=fixtures,lua_sha256=hashlib.sha256(lua).hexdigest(),
                    actor_result_sha256=hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                    rounds=len(actor),load_maps_ms=int(total[-1]))
baseline=rows[names[0]]
for name in names[1:]:
    current=rows[name]
    assert current['fixtures']==baseline['fixtures']
    assert current['lua_sha256']==baseline['lua_sha256']
    assert current['actor_result_sha256']==baseline['actor_result_sha256']
    assert current['driver']['faction_gate']=='FACTION_OK'
    assert current['driver']['power_gate']=='POWER_OK each round'
proof=dict(status='identical 36 of 36 outcomes; generated fixture and Lua identical; faction and power gates passed',
           runs={k:dict(start_utc=v['driver']['start_utc'],end_utc=v['driver']['end_utc'],
                       wall_seconds=v['driver']['wall_seconds'],load_maps_ms=v['load_maps_ms'],
                       rules_hash=v['setup']['rules_hash'],dll_hash=v['setup']['dll_hash'],
                       fixture_hash=v['setup'].get('fixtures_sha256',''),lua_sha256=v['lua_sha256'],
                       actor_result_sha256=v['actor_result_sha256'],rounds=v['rounds']) for k,v in rows.items()})
full=rows['full-b0']; empty=rows['full-b0-empty']
proof['saved_total_seconds_full_to_empty']=round(full['driver']['wall_seconds']-empty['driver']['wall_seconds'],3)
proof['saved_load_maps_ms_full_to_empty']=full['load_maps_ms']-empty['load_maps_ms']
out=p/'runtime-lean-test-comparison.json'
out.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
print(out, 'total_saved_s',proof['saved_total_seconds_full_to_empty'],
      'load_maps_saved_ms',proof['saved_load_maps_ms_full_to_empty'])
