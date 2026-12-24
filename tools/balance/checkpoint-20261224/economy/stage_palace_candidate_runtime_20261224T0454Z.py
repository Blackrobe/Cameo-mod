from pathlib import Path
import os, hashlib, json, shutil
base=Path(r'C:/BALANCE_LAB')
src=base/'foreman'/'runtime-field-build-02'
dest=base/'economy'/'runtime-palace-candidate-field02-20261224T0454Z'
overlay=base/'combat-coverage'/'ornistrike-01'/'after'
source_proof=json.loads((base/'foreman'/'field-build-02'/'runtime-proof.json').read_text(encoding='utf-8'))
expected=json.loads((base/'foreman'/'field-build-02'/'expected-yaml.json').read_text(encoding='utf-8'))
receipt=json.loads((base/'combat-coverage'/'ornistrike-01'/'receipt.json').read_text(encoding='utf-8'))
changed={
 'mods/cameo/ContentPacks/D2k/Atreides/yaml/aircraft.yaml':'62343a0253160cde25bbcbcfa6e5e68e5ccccddac78dc9a1ad388c158ef6612f',
 'mods/cameo/ContentPacks/D2k/Atreides/yaml/buildings.yaml':'e8a78cc7d2da097aa29b0c4658be60b23bd99b85b5c89d437bd04877b1df2776',
}
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
if dest.exists(): raise RuntimeError(f'refusing existing destination: {dest}')
for rel,want in changed.items():
    entry=receipt['files'].get(rel)
    if not entry or entry['after']!=want: raise RuntimeError(f'receipt mismatch for {rel}')
    src_candidate=overlay/Path(rel)
    if sha(src_candidate)!=want: raise RuntimeError(f'candidate mismatch for {rel}')
    if sha(src/Path(rel))!=entry['before']: raise RuntimeError(f'field02 base mismatch for {rel}')
for root,dirs,files in os.walk(src):
    if os.path.islink(root): raise RuntimeError(f'junction or symlink in runtime: {root}')
    if any(os.path.islink(os.path.join(root,n)) for n in dirs+files): raise RuntimeError(f'junction or symlink under {root}')
changed_paths=set(changed)
source_files=sorted((p for p in src.rglob('*') if p.is_file()),key=lambda p:p.relative_to(src).as_posix())
dest.mkdir(parents=True)
linked=0; copied=0
for s in source_files:
    rel=s.relative_to(src).as_posix(); d=dest/Path(rel); d.parent.mkdir(parents=True,exist_ok=True)
    if rel in changed_paths:
        shutil.copy2(overlay/Path(rel),d); copied+=1
    else:
        os.link(s,d); linked+=1
# Verify expected YAML set and aggregate from field02 plus exactly two candidate overrides.
for rel,want in changed.items(): expected[rel]=want
actual_yaml=sorted(p for p in (dest/'mods'/'cameo').rglob('*.yaml') if p.relative_to(dest/'mods'/'cameo').parts[0]!='maps')
missing=[]; mismatches=[]; aggregate=hashlib.sha256()
for p in actual_yaml:
    rel_cameo=p.relative_to(dest/'mods'/'cameo').as_posix(); rel='mods/cameo/'+rel_cameo; got=sha(p); want=expected.get(rel)
    if want is None: missing.append(rel)
    elif got!=want: mismatches.append({'path':rel,'expected':want,'actual':got})
    aggregate.update(rel_cameo.encode()+b'\0'+p.read_bytes())
for rel in expected:
    if not (dest/Path(rel)).is_file(): missing.append(rel)
dll=hashlib.sha256(); dll_paths=sorted(dest.glob('OpenRA*.dll'))
for p in dll_paths: dll.update(p.name.encode()+b'\0'+p.read_bytes())
file_count=sum(len(fs) for _,_,fs in os.walk(dest))
proof={
 'runtime':str(dest),'source_runtime':str(src),'source_runtime_proof':str(base/'foreman'/'field-build-02'/'runtime-proof.json'),
 'source_yaml_manifest_sha256':hashlib.sha256((base/'foreman'/'field-build-02'/'expected-yaml.json').read_bytes()).hexdigest(),
 'files':file_count,'source_files':len(source_files),'hardlinked_unchanged_files':linked,'physically_copied_candidate_files':copied,
 'candidate_paths':{rel:{'source_sha256':sha(src/Path(rel)),'candidate_sha256':sha(dest/Path(rel)),'expected_sha256':want} for rel,want in changed.items()},
 'yaml_expected':len(expected),'yaml_actual':len(actual_yaml),'yaml_missing':sorted(set(missing)),'yaml_mismatches':mismatches,'yaml_aggregate':aggregate.hexdigest(),
 'dll_count':len(dll_paths),'dll_aggregate':dll.hexdigest(),'dll_matches_source':dll.hexdigest()==source_proof['dll'],
 'source_input_count':source_proof['inputs'],'safety':'No shared runtime writes. All files except the two candidate YAML files are hard links to field-build-02; no asset paths were changed.'
}
out=base/'economy'/'palace-candidate-runtime-proof-20261224T0454Z.json';out.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
print(json.dumps(proof,indent=2))
if proof['files']!=source_proof['inputs'] or linked+copied!=source_proof['inputs'] or copied!=2 or len(actual_yaml)!=len(expected) or missing or mismatches or not proof['dll_matches_source']:
    raise RuntimeError('candidate runtime verification failed; see proof')
