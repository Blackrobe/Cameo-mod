from pathlib import Path as p
import hashlib, json, re, csv, datetime as dt, collections as co
ev=p(__file__).resolve().parent.parent
def sha(data):return hashlib.sha256(data).hexdigest()
root=p.home()/'repo/Cameo-mod'
f=ev/'foreman';cd=ev/'combat-coverage'
def read(z):return json.loads(z.read_bytes())
def dig(z):return sha(z.read_bytes())
def rows(z):return list(csv.DictReader(z.open(encoding='utf-8-sig')))
def write_one(z,x):
 assert z.is_file()
 prev=read(z)
 for k in ('at','utc'):
  if k in prev and k in x:x[k]=prev[k]
 assert prev==x
 return dig(z)
def snapshot(name):
 root=f/name;d=read(root/'proof.json')
 for u in ('rounds','pairs'):assert d[u]==dig(root/(u+'.csv'))
 return rows(root/'pairs.csv')
def issue_record(seq,what,proofname,payload,items):
 out=f/proofname
 at=dt.datetime.now(dt.timezone.utc).isoformat()
 body=dict(at=at,**payload)
 encoded=json.loads(json.dumps(body))
 sign=write_one(out,encoded);records=[]
 for roster_kind,actor,status,conditions in items:
  assert status in ('role','technical','integrated','open') and actor==actor.lower()and conditions.strip()and actor in scope_rows
  records.append(dict(id=actor,kind=roster_kind,state=status,asof=at,proof=out.relative_to(ev).as_posix(),sha256=sign,open=conditions))
 new=f/'verified'/('%04d-%s.json'%(seq,what))
 print(out.name,sign,new.name,write_one(new,{'items':records}))
scope_rows={r['actor_id']:r for r in rows(ev/'roster-start-d3b167a46a47.csv')}

k='ornistrike-02';w=cd/k; rr=read(w/'receipt.json');ng=f/'rules-reader';a=ng/'stock.json';b=ng/(k+'.json');probe=f/(k+'-read-only/read-only-proof.json')
s=read(a);t=read(b)
assert dig(a)==read(f/'reader-crosscheck-01.json')['images']['stock']['sha'] and dig(b).startswith('7656f96b3b950cf6')
assert dig(probe).startswith('85736d8731cfaffa')and read(probe)['inputs']==dig(w/'receipt.json')
assert dig(w/'change.patch').startswith('068b791f13c5783a')and dig(cd/'ornistrike-hud-02/change.patch').startswith('51176288ce893a99')
assert s['weapons']==t['weapons']and len(t['rules'])==4523
assert set(s['rules'])|{'atreides_ornithopter_bomber'}==set(t['rules'])
assert [x for x in s['rules'] if s['rules'][x]!=t['rules'][x]]==['atreides_palace']
saved=f/'orni01-mobile'; cli={}
for x in ['atreides_ornithopter','atreides_ornithopter_bomber','atreides_palace']:
 before=saved/(x+'.yaml');cli[x]=dig(before)
 if x!='atreides_palace':assert (t['rules'][x]+'\r\n').encode()==before.read_bytes()
v=(saved/'atreides_palace.yaml').read_text(encoding='utf-8-sig').rstrip('\n')
for a1,a2 in [('\tIconImage: atreides_ornithopter','\tIconImage: ornithopter\n\tIcons:\n\t\t1: icon'),('\tName: Fremen Guerilla\n\tDescription: Deploys 3 Fremen warriors anywhere on map\n\tIcon: fremenicon','\tNames:\n\t\t1: actor_atreides_fremen.name\n\tDescriptions:\n\t\t1: Automatically produces three Desert Phantoms at open Palace exits.\n\tIconImage: fremen_faction\n\tIcons:\n\t\t1: icon')]:assert v.count(a1)==1;v=v.replace(a1,a2)
assert v==t['rules']['atreides_palace'].rstrip('\n')
man=(root/'mods/cameo/mod.yaml').read_text(encoding='utf-8-sig')
pack=(root/'mods/cameo/ContentPacks/D2k/Atreides/content.yaml').read_text(encoding='utf-8-sig')
assert '\nInclude: ContentPacks/D2k/Atreides/content.yaml' in man and '\n\tcameo|sequences/d2k.yaml' in man and '\n\tContentPacks|D2k/Atreides/yaml/sequences.yaml' in pack and '\n\tContentPacks|D2k/Atreides/translations/en.ftl' in pack
assert 'Atreides/files/icons: d2k_atreides_icons' in man
for key,details in rr['asset_check'].items():
 z=root/details['sequence'];assert dig(z)==details['seq_hash']
 lines=z.read_text(encoding='utf-8-sig').splitlines();i=details['icon_line']-1
 assert next(u for u in reversed(lines[:i])if u and not u[0].isspace()and not u.startswith('#'))==key+':'
 assert lines[i]=='\ticon:' and lines[i+1]=='\t\tFilename: d2k_atreides_icons|'+details['file']
 icon=root/'mods/cameo/ContentPacks/D2k/Atreides/files/icons'/details['file'];assert dig(icon)==details['asset_hash']
ft=root/rr['ftl']['path'];assert dig(ft)==rr['ftl']['sha256']and re.search(r'^actor_atreides_fremen =\n\s*\.name = Desert Phantom$',ft.read_text(encoding='utf-8-sig'),re.M)
bundle=root/'engine/OpenRA.Game/FluentBundle.cs';assert 'if (!TryGetMessage(key, out var message, args))\n\t\t\t\tmessage = key;'in bundle.read_text(encoding='utf-8-sig')
print(write_one(f/'ornistrike-02-native.json',dict(time=read(f/'ornistrike-02-native.json')['time'],packet=dig(w/'receipt.json'),patch=dig(w/'change.patch'),sources=rr['files'],reader=dig(b),base=dig(a),benchmark=cli,baseline_changed=['atreides_palace'],added=['atreides_ornithopter_bomber'],weapons_unchanged=len(t['weapons']),hud_only_vs_01=True,assets=rr['asset_check'],ftl=rr['ftl'],literal_fallback=dig(bundle),pending='Scripted native HUD, true production and strike on separated fixtures. No final visual confirmation.')))
