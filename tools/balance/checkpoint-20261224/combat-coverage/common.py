from pathlib import Path
import sys,json,csv,gzip,collections,re,os,statistics
from functools import lru_cache
D=Path(__file__).resolve().parent
r=json.loads(gzip.decompress((D/'resolved.json.gz').read_bytes()))
acq=json.loads((D/'acquisition.json').read_bytes())
assert r['hash']==acq['hash']
A=r['actors'];W=r['weapons']
def vals(d,key):return [v for k,v in d.items() if k.split('@')[0]==key]
def field(d,k,p='$',default=''):
 v=d.get(k)
 return v.get(p,default) if isinstance(v,dict)else (v if p=='$' and v is not None else default)
def spl(s):return [i.strip() for i in str(s or '').split(',')if i.strip()]
def traits(a):return set(A[a]['__traits'].split('|'))
def num(s):
 if isinstance(s,dict):s=s.get('$','')
 try:return float(str(s).split(',')[0])
 except:return 0
def arms(n):
 return [v for k,v in A[n].items() if 'Armament'in k.split('@')[0]and isinstance(v,dict)and v.get('Weapon')]
def weapons(n):return [w['Weapon']for w in arms(n)]
def quickhit(w):
 return any(isinstance(wh,dict)and any(num(wh.get(nn,''))>0 for nn in ('Damage','Percentage','Percent'))for wh in vals(W.get(w,{}),'Warhead'))
def quick(a):return any(quickhit(w)for w in weapons(a))or any('CarrierMaster'in k for k in traits(a))
def mobile(a):return bool(traits(a)&{'Mobile','Aircraft','Helicopter','Fly','Jumpjet','InfantryBody'})and 'Building'not in traits(a)and bool(field(A[a],'Health','HP'))
def build(a):return a in A and field(A[a],'Buildable','Queue')
def closure(k):
 r=collections.defaultdict(set)
 for f,ns in acq[k].items():
  for n in ns:
   if build(n):r[n].add(f)
 return r
base=closure('regular');opt=closure('options')
eligible=sorted(set(base)|set(opt))
bodies=[a for a in eligible if mobile(a)]
q=[a for a in bodies if quick(a)]
