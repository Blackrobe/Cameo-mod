from wave3_buffer import *
from pathlib import Path
import sys
mo='ixian_mongoose';ar='asianalliance_veteranarcher';so='ra1_soviets_heavytank';ha='harkonnen_sardaukar';hk='ixian_heavykodatank';ko='ixian_kodatank';hv='ts_gdi_hovermlrs';fa='ts_gdi_falconenforcer';sm='asianalliance_japanesesamurai';cy='ts_nod_attackcycle';ly='ts_gdi_titanmkii';aa='ra1_allies_rifleinfantry';bug='ts_nod_attackbuggy';corr='corrino_sardaukar_bazooka';tk='tkm_technical'
s12=[
(mo,[GT,NL,GH],[GL,L],[hv],'Missile vehicle vs two tank classes and Humvee. Watch infantry weakness. Compare Hover MLRS. Keep tech and upgrades distinct.'),
(ar,[GT,NL,GH],[GL,L],[corr],'450 launcher vs tank and Humvee under anti-infantry fire. Compare mobile Corrino bazooka, no rank.'),
(so,[GT,GH,NB],[B,S1],[ly],'1450 heavy armor with explicit anti-vehicle role. Verify armor and light scouts against high-speed launchers. Test MkII as a premium peer.'),
(ha,[bug,GH,NB],[L,GN],[ar],'Check Sardaukar against lighter vehicles, AA deferred with two independent line infantry responses. Archer compares against overlapping objectives.'),
(hk,[GT,GH,NB],[B,S1],[dev],'Heavy Koda anti-vehicle family. Include Army and TS Nod alternatives to marginal TKM long approach. Dry Devourer control.'),
(ko,[GT,GH,NB],[B,S1],[T],'Basic Koda on the same classes and true launchers. Compare Titan at close and adverse starts.')]
s13=[
(hv,[hk,ko,bug],[TL,aa],[cy],'Missile vehicle versus two Koda classes and Buggy. Keep two independent infantry controls.'),
(fa,[hk,ko,bug],[TL,aa],[ar],'Heavy launcher. Contrast Veteran Archer against identical vehicle and rifle jobs.'),
(ar,[hk,ko,bug],[TL,aa],[S1],'Check affordable specialist on Heavy Koda and base Koda against other launchers. Retain rifle counter.'),
(cy,[hk,ko,GH],[L,aa],[mo],'Fast anti-vehicle raider without AA. Compare Koda exposure to Hover MLRS.'),
(sm,[GL,L,B,S1],[GH],['corrino_sardaukar_berserker'],'Close anti-infantry. Confirm actual delivery, elapsed contact and anti-infantry vehicle response. No scripted focus.'),
('cabal_mantis',[GN,TL,GH,NB],[NL],[bug],'Infantry and light-armor hunter. Existing GDI and air controls. Review soft vehicle peer.')]
def run(k,save=False):
 spec={12:s12,13:s13}[k]
 rows=pack(k,spec,'field-crosscheck',False)
 overlap={frozenset((a['actor_id'],a['opponent'])) for i in range(1,k) if (D/f'wave3-{i:02}/pairs.csv').exists()for a in readcsv(D/f'wave3-{i:02}/pairs.csv')}
 hits=[(v['actor_id'],v['opponent'])for v in rows if frozenset((v['actor_id'],v['opponent']))in overlap]
 print('overlap',hits)
 bad=guard(spec)
 if not save:return
 assert not hits and not bad and len(rows)==36
 folder=D/f'wave3-{k:02}';folder.mkdir(exist_ok=True)
 guard(spec,folder);pack(k,spec,'field-crosscheck',True)
 f=D.parent/'foreman/routes1223';ids={v[0]for v in spec}
 evidence=[x for x in readcsv(f/'appearances.csv')if x['id']in ids and x['own']=='1'and x['ordered']=='1']
 strict(folder/'ordinary.csv',encode(evidence))
 strict(folder/'field-inputs.json',jsonb(dict(source=lp.hashfile(f/'appearances.csv'),evidence=lp.hashfile(folder/'ordinary.csv'),questions=lp.hashfile(folder/'pairs.csv'),scope='Native AI stance, exact orders, no Tiberium. Ordinary production exposure is not controlled matchup credit. No pricing from labels.')))
if __name__=='__main__':run(int(sys.argv[1]),'save'in sys.argv)
