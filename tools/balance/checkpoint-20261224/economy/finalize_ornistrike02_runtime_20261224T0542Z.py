from pathlib import Path
import hashlib,json,os
root=Path(r'C:/BALANCE_LAB')
base=root/'foreman'/'runtime-field-build-02'
out=root/'economy'/'runtime-ornistrike02-private-field02-20261224T0541Z'
field=root/'foreman'/'field-build-02'
patch=root/'combat-coverage'/'ornistrike-02'
expected_file=field/'expected-yaml.json'
expected=json.loads(expected_file.read_text(encoding='utf-8'))
if len(expected)!=779: raise ValueError(f'expected YAML registry drift: {len(expected)}')
changed={
 'mods/cameo/ContentPacks/D2k/Atreides/yaml/aircraft.yaml':'62343a0253160cde25bbcbcfa6e5e68e5ccccddac78dc9a1ad388c158ef6612f',
 'mods/cameo/ContentPacks/D2k/Atreides/yaml/buildings.yaml':'2a029919adc9326381bb8c2d5ceed6d045a058c263c50f69bacd171e12fdf886',
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
source_receipt=json.loads((patch/'receipt.json').read_text(encoding='utf-8'))
for rel,want in changed.items():
    if source_receipt['files'][rel]['after']!=want: raise ValueError(f'patch receipt mismatch: {rel}')
    if sha(base/rel)!=source_receipt['files'][rel]['before']: raise ValueError(f'base yaml mismatch: {rel}')
    if sha(out/rel)!=want: raise ValueError(f'overlay hash mismatch: {rel}')
    if os.path.samefile(base/rel,out/rel): raise ValueError(f'overlay was not copied privately: {rel}')
for rel,want in expected.items():
    target=changed.get(rel,want)
    if sha(out/rel)!=target: raise ValueError(f'active yaml mismatch: {rel}')
    if rel not in changed and not os.path.samefile(base/rel,out/rel): raise ValueError(f'non-overlay YAML not linked to immutable base: {rel}')
all_dll=sorted(out.glob('OpenRA*.dll'))
if len(all_dll)!=15: raise ValueError(f'DLL count {len(all_dll)}')
dll=hashlib.sha256()
for f in all_dll: dll.update(f.name.encode()+b'\0'+f.read_bytes())
if dll.hexdigest()!='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9': raise ValueError('DLL aggregate changed')
file_count=sum(len(files) for _,_,files in os.walk(out))
if file_count!=34160: raise ValueError(f'input count drift {file_count}')
proof={
 'runtime':str(out), 'base_runtime':str(base), 'base_runtime_proof_sha256':sha(field/'runtime-proof.json'),
 'source_receipt_sha256':sha(patch/'receipt.json'), 'input_files':file_count,
 'all_yaml_files':sum(1 for _ in out.rglob('*.yaml')), 'active_expected_yaml_files':len(expected),
 'approved_overlay':{r:sha(out/r) for r in changed}, 'unmodified_active_yaml_samefile_as_base':len(expected)-len(changed),
 'dll_count':len(all_dll), 'dll_aggregate_sha256':dll.hexdigest(),
 'private_copies':2, 'all_other_files_hardlinked_to_immutable_base':file_count-2,
 'scope':'Two approved Atreides YAML files copied as private regular files. Every other runtime file remains a hardlink to field-build-02 and must not be edited.',
 'limitation':'This is runtime staging and hash verification only; native gameplay still pending.'
}
receipt=root/'economy'/'ornistrike02-runtime-proof-20261224T0542Z.json'
receipt.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
print(json.dumps(proof,indent=2))
