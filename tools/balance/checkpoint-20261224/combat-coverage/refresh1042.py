"""Re-run independent full-match channel checks for the current second window without mutating older receipts."""
import field_gate as f
def refresh(stamp):
 f.src=f.D.parent/('foreman/field'+stamp);f.fout=f.D/('field-'+stamp);f.idx=f.jload(f.src/'match-index.json')
 assert all(f.lp.hashfile(f.src/p)==sha for p,sha in f.idx['files'].items())
 f.sides={(v['uid'],v['seat']):v for v in f.readcsv(f.src/'sides.csv')}
 f.units=f.readcsv(f.src/'actors.csv');f.events=f.readcsv(f.src/'events.csv')
 f.fout.mkdir(exist_ok=True)
 f.directions()
if __name__=='__main__':refresh('1042')
