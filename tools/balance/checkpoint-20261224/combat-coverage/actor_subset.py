"""Read-only snapshot of complete inherited traits for six adjudications and W3 contact groups."""
from full_reach import all_traits
from field_gate import *
FO=D/'field-1042'
def pins():
 keys=set(approved)|{'corrino_sardaukar_berserker','corrino_sardaukar_sword','wc2_grunt'}
 for i in range(1,9):
  for v in readcsv(D/f'wave3-{i:02}/pairs.csv'):
   keys.update([v['actor_id'],v['opponent']])
 for v in readcsv(D/'native/corrino-extended-01-orders-2000/pairs.csv'):keys.update([v['actor_id'],v['opponent']])
 return keys&set(A)
def extract():
 names=pins();data={n:o for n,o in all_traits()if n in names}
 assert set(data)==names
 dest=FO/'traits.json.gz'
 import gzip
 strict(dest,gzip.compress(jsonb(dict(input=lp.hashfile(D/'actor-traits.json.gz'),actors=data)),mtime=0))
 print(len(names),lp.hashfile(dest))
def selected():
 import gzip
 d=json.loads(gzip.decompress((FO/'traits.json.gz').read_bytes()))
 assert d['input']==lp.hashfile(D/'actor-traits.json.gz')
 return d['actors']
if __name__=='__main__':extract()
