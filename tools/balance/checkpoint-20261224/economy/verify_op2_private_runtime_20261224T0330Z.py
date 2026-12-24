from pathlib import Path
import hashlib,json
base=Path(r'''C:/BALANCE_LAB''')
rt=base/'economy/runtime-op2-private-20261224T0318Z'
manifest=json.loads((base/'foreman/field-build-01/manifest.json').read_text(encoding='utf-8'))
expected=json.loads((base/'foreman/field-build-01/expected-yaml.json').read_text(encoding='utf-8'))
op2=(base/'combat-coverage/op2-crate-01/after/mods/cameo/rules/misc.yaml').read_bytes()
op2hash=hashlib.sha256(op2).hexdigest();miss=[];bad=[];agg=hashlib.sha256()
files=sorted(f for f in (rt/'mods/cameo').rglob('*.yaml') if f.relative_to(rt/'mods/cameo').parts[0]!='maps')
for f in files:
 rel_cameo=f.relative_to(rt/'mods/cameo').as_posix();rel='mods/cameo/'+rel_cameo;want=expected.get(rel)
 if want is None:miss.append(rel)
 b=f.read_bytes();got=hashlib.sha256(b).hexdigest()
 if rel=='mods/cameo/rules/misc.yaml':
  if got!=op2hash:bad.append({'path':rel,'expected_op2':op2hash,'actual':got})
 elif want is not None and got!=want:bad.append({'path':rel,'expected_field_build':want,'actual':got})
 agg.update(rel_cameo.encode()+b'\0'+b)
for rel in expected:
 if not (rt/Path(rel)).is_file():miss.append(rel)
dll=hashlib.sha256()
for f in sorted(rt.glob('OpenRA*.dll')):dll.update(f.name.encode()+b'\0'+f.read_bytes())
rules=rt/'mods/cameo/rules';reparse=rules.is_symlink() or rules.is_junction()
result={'runtime':str(rt),'yaml_count_expected':len(expected),'yaml_count_actual':len(files),'yaml_missing':sorted(set(miss)),'yaml_mismatches':bad,'op2_misc_sha256':op2hash,'candidate_yaml_aggregate_with_op2':agg.hexdigest(),'dll_count':len(list(rt.glob('OpenRA*.dll'))),'dll_aggregate':dll.hexdigest(),'dll_matches_manifest':dll.hexdigest()==manifest['dll'],'rules_path_is_link':reparse,'runtime_common_sha256':hashlib.sha256((rt/'OpenRA.Mods.Common.dll').read_bytes()).hexdigest()}
out=base/'economy/op2-private-runtime-verification.json';out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))
if len(files)!=len(expected) or miss or bad or dll.hexdigest()!=manifest['dll'] or reparse or op2hash!='aab4883e3276d4943233771f46473b67a29355218c388be70ceb7891cbc5c2ed':raise SystemExit(1)