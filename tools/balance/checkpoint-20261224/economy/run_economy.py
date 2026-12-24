import sys, pathlib, json, time, hashlib, subprocess, os
E=pathlib.Path(__file__).resolve().parent
R=pathlib.Path(r'C:/BUILDUSER\repo\Cameo-mod')
sys.path.insert(0,str(R/'tools'/'ai'))
import run_ai_match_batch as m
runtime=E/'runtime'
def launch(fa,fb,tag,limit=1,bot='hard'):
    out=E/'runs'/tag
    out.mkdir(parents=True,exist_ok=False)
    matchup={'side_a':{'faction':fa,'bot':bot},'side_b':{'faction':fb,'bot':bot},'variant':tag}
    v=out/'variants'/tag
    m.write_variant_from_oramap(m.DEFAULT_MAP,v,matchup,limit)
    leaf=m.prepare_match_support(out,out/'variants',tag,1,0,1,'dev')
    args=['Game.Mod=cameo-dev','Sound.Device=none',f'Engine.EngineDir={runtime}',f'Engine.ModSearchPaths={runtime / "mods"}',f'Engine.SupportDir={leaf}',f'Launch.Map={tag}',f'Launch.Benchmark={m.BENCHMARK_PREFIX}','Game.Platform=Null']
    running=subprocess.check_output(['powershell','-NoProfile','-Command','@(Get-Process OpenRA -ErrorAction SilentlyContinue).Count'],text=True)
    if int(running.strip())>=3: raise RuntimeError('game cap reached')
    started=time.time()
    code,output,status=m.run_match(runtime/'OpenRA.exe',runtime,args,3600,leaf/'Logs'/'debug.log',120)
    (out/'console.log').write_text(output,encoding='utf-8')
    logs=leaf/'Logs'; graphics=(logs/'graphics.log').read_text(errors='replace') if (logs/'graphics.log').exists() else ''
    debug=(logs/'debug.log').read_text(errors='replace') if (logs/'debug.log').exists() else ''
    proof={'factions':[fa,fb],'bot':bot,'limit':limit,'exit_code':code,'status':status,'elapsed':time.time()-started,'null':m.HEADLESS_LOG_MARKER in graphics,'dev_loaded':'[CAMEO-DEV] Dev assembly loaded' in debug,'exceptions':[p.name for p in logs.glob('exception-*.log')], 'match_log':str(logs/m.MATCH_LOG),'runtime_sha256':hashlib.sha256((runtime/'OpenRA.Mods.Common.dll').read_bytes()).hexdigest()}
    (out/'proof.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
    print(json.dumps(proof),flush=True)
    return proof
if __name__=='__main__':
    launch(sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]) if len(sys.argv)>4 else 1)

