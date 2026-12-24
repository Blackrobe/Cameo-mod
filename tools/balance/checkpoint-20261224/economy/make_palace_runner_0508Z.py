from pathlib import Path
base=Path(r'C:/BALANCE_LAB\economy')
src=base/'run_palace_airstrike_probe_20261224T0504Z.py'
dst=base/'run_palace_airstrike_probe_20261224T0508Z.py'
s=src.read_text(encoding='utf-8')
s=s.replace('20261224T0504Z','20261224T0508Z')
s=s.replace('Factions: td_gdi, armymen, td_nod','Factions: td_gdi')
if s==src.read_text(encoding='utf-8'): raise SystemExit('no replacements')
dst.write_text(s,encoding='utf-8')
print(dst)
