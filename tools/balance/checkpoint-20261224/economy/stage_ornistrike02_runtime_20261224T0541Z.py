from pathlib import Path
import hashlib, json, os, shutil
root=Path(r'C:/BALANCE_LAB')
base=root/'foreman'/'runtime-field-build-02'
base_proof=root/'foreman'/'field-build-02'/'runtime-proof.json'
patch=root/'combat-coverage'/'ornistrike-02'
overlay=patch/'after'/'mods'/'cameo'/'ContentPacks'/'D2k'/'Atreides'/'yaml'
out=root/'economy'/'runtime-ornistrike02-private-field02-20261224T0541Z'
receipt=json.loads((patch/'receipt.json').read_text(encoding='utf-8'))
expected={
 'mods/cameo/ContentPacks/D2k/Atreides/yaml/aircraft.yaml': '62343a0253160cde25bbcbcfa6e5e68e5ccccddac78dc9a1ad388c158ef6612f',
 'mods/cameo/ContentPacks/D2k/Atreides/yaml/buildings.yaml': '2a029919adc9326381bb8c2d5ceed6d045a058c263c50f69bacd171e12fdf886',
}
if not base.is_dir() or not base_proof.is_file(): raise FileNotFoundError('field-build-02 source or proof missing')
if out.exists(): raise FileExistsError(out)
for rel,want in expected.items():
    src=overlay/Path(rel).name
    if not src.is_file() or hashlib.sha256(src.read_bytes()).hexdigest()!=want: raise ValueError(f'overlay mismatch: {rel}')
    if receipt['files'][rel]['after']!=want: raise ValueError(f'receipt mismatch: {rel}')
    basefile=base/rel
    if hashlib.sha256(basefile.read_bytes()).hexdigest()!=receipt['files'][rel]['before']: raise ValueError(f'base input mismatch: {rel}')
out.mkdir(parents=True)
linked=0; copied=[]; seen=set()
for current, dirs, files in os.walk(base, followlinks=False):
    rel_dir=Path(current).relative_to(base)
    dest_dir=out/rel_dir
    dest_dir.mkdir(parents=True,exist_ok=True)
    for name in files:
        src=Path(current)/name
        rel=(rel_dir/name).as_posix()
        dst=dest_dir/name
        if rel in expected:
            shutil.copyfile(overlay/name,dst)
            copied.append(rel)
        else:
            os.link(src,dst)
            linked+=1
        seen.add(rel)
missing=set(expected)-seen
if missing: raise RuntimeError(f'missing overlay targets from source: {sorted(missing)}')
if len(seen)!=34160: raise ValueError(f'input count drift: {len(seen)}')
for rel,want in expected.items():
    got=hashlib.sha256((out/rel).read_bytes()).hexdigest()
    if got!=want: raise ValueError(f'final target mismatch {rel}: {got}')
# Every ordinary file must remain byte-identical to field-build-02; the two approved overlays are the only exceptions.
changed=[]
for rel in seen:
    if rel in expected: continue
    a=base/Path(rel); b=out/Path(rel)
    if a.stat().st_size!=b.stat().st_size or hashlib.sha256(a.read_bytes()).digest()!=hashlib.sha256(b.read_bytes()).digest(): changed.append(rel)
if changed: raise ValueError(f'unexpected file drift: {changed[:5]}')
yamls=sorted(p.relative_to(out).as_posix() for p in out.rglob('*.yaml'))
dlls=sorted(out.glob('OpenRA*.dll'))
if len(yamls)!=779 or len(dlls)!=15: raise ValueError(f'count drift YAML={len(yamls)} DLL={len(dlls)}')
dllh=hashlib.sha256()
for p in dlls: dllh.update(p.name.encode()+b'\0'+p.read_bytes())
base_dllh=hashlib.sha256()
for p in sorted(base.glob('OpenRA*.dll')): base_dllh.update(p.name.encode()+b'\0'+p.read_bytes())
if dllh.hexdigest()!=base_dllh.hexdigest() or dllh.hexdigest()!='9f4cb527adc373cc668de9bffcc29beecaed9e79cbd0c40e14ea1dafe8902ac9': raise ValueError('DLL aggregate mismatch')
proof={
 'stage':'ornistrike-02 private runtime for native test only',
 'base_runtime':str(base), 'base_runtime_proof_sha256':hashlib.sha256(base_proof.read_bytes()).hexdigest(),
 'runtime':str(out), 'source_receipt_sha256':hashlib.sha256((patch/'receipt.json').read_bytes()).hexdigest(),
 'private_overlay':{rel:hashlib.sha256((out/rel).read_bytes()).hexdigest() for rel in expected},
 'yaml_count':len(yamls), 'file_count':len(seen), 'hardlinked_unmodified_files':linked,
 'dll_count':len(dlls), 'dll_aggregate_sha256':dllh.hexdigest(),
 'unexpected_differences':changed, 'scope':'only two copied YAML overlays differ; all other runtime files hardlinked read-only to field-build-02; never edit any shared hardlink or artwork',
}
proof_path=root/'economy'/'ornistrike02-runtime-proof-20261224T0541Z.json'
proof_path.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
print(json.dumps(proof,indent=2))
