"""Collect active rule inputs with the local Cameo resolver. Does not run the game."""
import argparse,collections,functools,gzip,hashlib,json,os,pathlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def flat(n):
    if not n.children: return n.value or ""
    return {"$":n.value or "",**{c.key:flat(c) for c in n.children}}
def key(k):return k.split('@',1)[0]
def reduced(n):
    # Preserve operational game traits, drop cosmetic and statistical UI noise.
    names=('Health','Armor','Valued','Buildable','Mobile','Aircraft','Building','Immobile','Tooltip','ActorPreviewPlaceBuildingPreview','RevealsShroud','DetectCloaked','Cloak','BotRoles','GainsExperience','Targetable','WithInfantryBody','TakeCover','BuildingInfo','CustomBuildTimeValue','Cargo','AmmoPool','ExternalCondition','ConditionManager','Selectable','AutoTarget','AutoTargetPriority','Turreted','KillsSelf','ResourceCollector','ProvidesPrerequisite','ForcedHealth','Produces','Repairable','RepairableNear','TakeCover','Passenger','Husk','Valued','ClassicProductionQueue','ReloadAmmoPool','GrantConditionOnMovement','GrantConditionOnDeploy','ProvidesTechPrerequisite','GrantConditionOnPrerequisite','FireWarheadsOnDeath')
    return {c.key:flat(c) for c in n.children if key(c.key) in names or any(sub in key(c.key).lower() for sub in ('armament','attack','drones','carrier','slaves','master','harvester','produ','transform','supportpower','weapon','defense','spawn','mindcontrol','deploy','charge','fire','warhead','bomb','explod','detonat','nuke','mine','spread','damage','captur','crush','paradrop','airstrike','missile','planted','upgrade','selfdestruct','converts','corrupt','infector','eject','repair','heal','strike','selfdestruct','detector'))}
def scan(root, out):
    root=Path(root).resolve()
    sys.path.insert(0,str(root/'tools/audit'))
    from miniyaml import Ruleset
    import cameo_model as cm
    class Active(Ruleset):
        def _merge_files(self,paths):
            if paths is self.manifest.sequences:return {}
            return super()._merge_files(paths)
    cm.Ruleset=Active
    model=cm.Model(root)
    rs=model.rs
    def active_hash():
        files={f.relative_to(root).as_posix():sha(f) for f in sorted(set(rs.manifest.rules+rs.manifest.weapons+rs.manifest.sources))}
        return hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    calc=active_hash()
    acquisition=out/"acquisition.json"
    a=json.loads(acquisition.read_text(encoding="utf-8")) if acquisition.exists() else {}
    sel=sorted({f.internal for f in model.real_factions() if f.selectable})
    print(len(sel),'selectable',len(rs.actors),len(rs.weapons),calc,flush=True)
    if a.get('hash')!=calc or a.get('factions')!=sel:
        lobby=frozenset(model.lobby_tokens())
        a={'hash':calc,'factions':sel,'lobby':sorted(lobby),'regular':{},'options':{}}
        # Cache the predicates of the repo's fixpoint per immutable resolved rule.
        elig=[rs.resolve(k) for k in rs.actors if not k.startswith('^')]
        pre={id(x):model.positive_prereqs(x)for x in elig if x}
        allowed={id(x):{s.strip().lower()for s in ((x.get('Buildable','Factions')or'').split('#')[0]).split(',')if s.strip()}for x in elig if x}
        bu={id(x):model.is_buildable(x)for x in elig if x}
        model.positive_prereqs=lambda x:pre[id(x)]
        model.is_buildable=lambda x:bu[id(x)]
        model._factions_allows=lambda x,f:not allowed[id(x)] or f.lower()in allowed[id(x)]
        for nm,extra in [('regular',frozenset()),('options',lobby)]:
            for f in sel:a[nm][f]=sorted(model.roster(f,extra))
        acquisition.write_text(json.dumps(a,separators=(',',':')),encoding="utf-8")
    ids=set().union(*[set(v) for v in a['options'].values()],*[set(v) for v in a['regular'].values()])
    actors={}
    for name,raw in rs.actors.items():
        if name.startswith(('^','$','-')):continue
        act=rs.resolve(name)
        if not act:continue
        nm=name.lower()
        row=reduced(act)
        row['__id']=name
        row['__kind']=model.unit_type(nm)
        row['__source']=Path(raw.file).resolve().relative_to(root).as_posix()+':'+str(getattr(raw,'line',''))
        row['__traits']='|'.join(sorted(set(key(c.key)for c in act.children)))
        actors[nm]=row
    print(len(actors),'concrete',len(ids),'potentially accessible',flush=True)
    weapons={}
    for name,raw in rs.weapons.items():
        if name.startswith(('^','$','-')):continue
        w=rs.resolve_weapon(name)
        if w:
            row=flat(w)
            if isinstance(row,dict):
                row['__source']=Path(raw.file).resolve().relative_to(root).as_posix()+':'+str(getattr(raw,'line',''))
                weapons[name]=row
    assert active_hash()==calc, 'Inputs changed during scan'
    with gzip.open(out/'resolved.json.gz','wt',encoding='utf-8',compresslevel=3)as f:
        json.dump({'root':str(root),'hash':calc,'actors':actors,'weapons':weapons},f,separators=(',',':'))
    print(len(weapons),'concrete weapons')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('repo');ap.add_argument('--output',default=HERE,type=Path)
    args=ap.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    scan(args.repo,args.output)
