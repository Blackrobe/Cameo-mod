"""Isolate individually justified hunks from a frozen candidate without touching any worktree."""
from scoped import *
from grouped import strict,jsonb,jload
def make(name,stages,source,expected,integrated=None):
 folder=ROOT/name
 patch=b'';files={}
 for p,(before,after)in stages.items():
  assert (h(before)==integrated[p]if integrated and p in integrated else canon(before)==canon(baseline(p)))and before!=after
  for side,raw in [('before',before),('after',after)]:strict(folder/side/p,raw)
  patch+=b''.join(difflib.diff_bytes(difflib.unified_diff,canon(before).splitlines(keepends=True),canon(after).splitlines(keepends=True),('a/'+p).encode(),('b/'+p).encode()))
  files[p]={'before':h(before),'after':h(after)}
 strict(folder/'change.patch',patch)
 # Git checks both complete snapshots outside the repositories. No indexing or applying.
 for side,flag in [('before',[]),('after',['--reverse'])]:
  subprocess.run(['git','apply','--check','--whitespace=error',*flag,str(folder/'change.patch')],cwd=folder/side,check=True,capture_output=True)
 if all(read(mobile/p)==after for p,(_,after)in stages.items()):git('apply','--check','--reverse',str(folder/'change.patch'))
 proof=dict(patch=h(patch),head=expect[1],source_zip=expect[2],files=files,forward=True,reverse=True,evidence=source,scope=expected)
 if integrated:proof['integrated_parents']=integrated
 strict(folder/'receipt.json',jsonb(proof));print(name,h(patch))
 return folder
def bazooka():
 p='mods/cameo/ContentPacks/ArmyMen/yaml/infantry.yaml';r=ROOT/'army-01';before=read(r/'before'/p);trial=read(r/'after'/p)
 start=before.index(b'\narmy_bazooka:');end=before.index(b'\narmy_mortar:',start)
 b=before[start:end];j=b.replace(b'Description: template_scout_infantry.description',b'Description: actor_e3.description')
 assert b!=j and j in read(mobile/p) and j in trial and b.count(b'Description:')==1
 after=before[:start]+j+before[end:]
 assert after.count(b'\n')==before.count(b'\n') and sum(l!=r for l,r in zip(before.splitlines(),after.splitlines()))==1
 delta=jload(base/'foreman/army-01-native-proof.json')
 assert delta['patch']==jload(r/'receipt.json')['patch']
 assert [x.replace('\t','') for x in delta['delta']['army_bazooka.yaml']['delta']]==['-Description: template_scout_infantry.description','+Description: actor_e3.description']
 assert list(jload(r/'resolved.json')['actor_changes']['army_bazooka'])==['/Buildable/Description']
 fluent=read(mobile/'mods/cameo/ContentPacks/TiberianDawn/Shared/translations/en.ftl')
 assert b'Anti-tank/Anti-aircraft infantry.'in fluent and b'Strong vs Tanks, Aircraft' in fluent
 return make('army-bazooka-tooltip',{p:(before,after)},['../foreman/army-01-native-proof.json','army-01/resolved.json'],'One Buildable.Description reference only. Retains pre-existing Army Men BotRoles. No balance values changed.')
if __name__=='__main__':bazooka()
