from pathlib import Path
import hashlib,json
base=Path(r'''C:/BALANCE_LAB''')
rt=base/'economy/runtime-field-build-01-private-20261224T0310Z'
manifest=json.loads((base/'foreman/field-build-01/manifest.json').read_text(encoding='utf-8'))
expected=json.loads((base/'foreman/field-build-01/expected-yaml.json').read_text(encoding='utf-8'))
def sha(b):return hashlib.sha256(b).hexdigest()
miss=[];bad=[];agg=hashlib.sha256();files=sorted(f for f in (rt/'mods/cameo').rglob('*.yaml') if f.relative_to(rt/'mods/cameo').parts[0]!='maps')
for f in files:
 rel_cameo=f.relative_to(rt/'mods/cameo').as_posix();rel='mods/cameo/'+rel_cameo;want=expected.get(rel)
 if want is None:miss.append(rel)
 b=f.read_bytes();got=sha(b)
 if want is not None and got!=want:bad.append({'path':rel,'expected':want,'actual':got})
 agg.update(rel_cameo.encode()+b'\0'+b)
for rel in expected:
 if not (rt/Path(rel)).is_file():miss.append(rel)
yaml_hash=agg.hexdigest();dll=hashlib.sha256()
for f in sorted(rt.glob('OpenRA*.dll')):dll.update(f.name.encode()+b'\0'+f.read_bytes())
result={'runtime':str(rt),'yaml_count_expected':len(expected),'yaml_count_actual':len(files),'yaml_missing':sorted(set(miss)),'yaml_mismatches':bad,'yaml_aggregate':yaml_hash,'yaml_matches_manifest':yaml_hash==manifest['candidate_yaml'],'dll_count':len(list(rt.glob('OpenRA*.dll'))),'dll_aggregate':dll.hexdigest(),'dll_matches_manifest':dll.hexdigest()==manifest['dll'],'common_dll':sha((rt/'OpenRA.Mods.Common.dll').read_bytes()),'manifest_sha256':manifest['manifest_sha256']}
out=base/'economy/field-build-01-private-verification.json';out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))
if len(files)!=len(expected) or miss or bad or yaml_hash!=manifest['candidate_yaml'] or dll.hexdigest()!=manifest['dll']:raise SystemExit(1)