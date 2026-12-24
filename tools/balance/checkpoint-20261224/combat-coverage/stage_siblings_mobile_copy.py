"""Install the reviewed three YAML files only. No Git index or shared tree writes."""
from mobile_changes import *
prior=prior_hashes('army-01','army-02','cabal-01','cabal-refinement','harkonnen-death-01','army-03-step')
src=ROOT/'death-siblings-01';doc=json.loads(read(src/'receipt.json'))
assert doc['patch']==h(read(src/'change.patch'))=='bbfa4655f27ae786c2c7688758b85505478995a48a7dc653d57f4fba39e9e78f'
assert doc['forward']and doc['reverse']and len(doc['files'])==3
changes={}
for p,v in doc['files'].items():
 assert read(pathsafe(p))==read(src/'before'/p)and h(read(pathsafe(p)))==v['before']
 assert h(read(src/'after'/p))==v['after']
 changes[p]=canon(read(src/'after'/p)).decode('utf-8')
git('apply','--check','--whitespace=error',str(src/'change.patch'))
save_delta('death-siblings-mobile-copy',changes,prior)
assert all(read(pathsafe(p))==read(src/'after'/p)for p in doc['files'])
git('apply','--check','--reverse',str(src/'change.patch'))
print('verified',len(changes),'full original files, exact after hashes, forward and reverse')
