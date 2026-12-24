"""Substitute only the complete clean replay, never the failed first pass."""
from curated import *
from ledger import encode
name='w2-p-09-replay'
def verify_hark():
 root=D.parent/'foreman/harkonnen-replay-80'
 assert lp.hashfile(root/'receipt.json')=='4a36d53882b00635f5bcc47ab4559845a86b1940d8ad43dc20174c06b3cec214'
 meta=jload(root/'receipt.json')
 assert meta['prefix_lines']==291 and lp.hashfile(root/'verified-rounds.csv')==meta['sha']
 assert meta['delta']==jload(D/'harkonnen-death-01/receipt.json')['files']
 setup=R/'harkonnen-death-01-80-plan';raw=R/'harkonnen-death-01-candidate-80-seed-876009'
 p,c=lp.ab.read_plan(setup);sup,v=lp.ab.read_plan(R/'wave2-primary-mixed-plan')
 assert c==meta['plan']and v==meta['parent']and sup['batches'][9]['records'][:80]==p['batches'][0]['records']
 assert jload(raw/'setup.json')['seed']==876009 and lp.hashfile(raw/'actor_receipts.json')==meta['metadata']['sha256']
 rule='4c902589461a0dec';rev='harkonnen-death-01'
 mix.known[setup.name]=c;REVISIONS[rule]=rev
 if not(G/name/'index.json').exists():bundle(name,[(raw,setup,rev)])
 assert len(read_bundle(name))==20
 rows=readcsv(G/name/'rounds.csv')
 assert len(rows)==80
 for r,x in zip(rows,readcsv(root/'verified-rounds.csv'),strict=True):
  for a,b in [('actor_id','actor_id'),('opponent','opponent'),('role','role'),('orientation','orientation'),('gap','gap'),('round','round'),('outcome','outcome'),('ticks','ticks'),('first_hurt','first_hit_received'),('enemy_first_hurt','first_hit_inflicted'),('credits','spend'),('enemy_credits','opponent_spend')]:
   assert r[a]==x[b],(a,b,r[a],x[b])
  assert r['raw_sha256']==x['source_sha256'] and r['lua_log']==x['log_sha256']
 strict(G/name/'checks.json',jsonb(dict(review=lp.hashfile(root/'receipt.json'),pairs=20,rounds=80,identical_original_log_lines=291,reference_batch=9,source_index=lp.hashfile(G/name/'index.json'),rule=rule,only_delta=meta['delta'],counts_as='One corrected primary result per record 1-80. Original 0, Apache and later 0.',limits=meta['limits'])))
 print('confirmed',name,lp.hashfile(G/name/'checks.json'))
if __name__=='__main__':verify_hark()
