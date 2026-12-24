from run_economy import launch, E
import run_economy
run_economy.runtime=E/'runtime-lean'
for a,b,tag in [('scrin','ts_nod','scrin-nod-ab'),('ts_nod','scrin','scrin-nod-ba')]:
    launch(a,b,tag,1,'hard')
