from buffer14 import *
import inspect,builtins
ids=['wc2_orcs_grunt','wc2_humans_footman','wc2_orcs_trollaxethrower','wc2_humans_elvenarcher','wc2_orcs_trollberserker','wc2_humans_elvenranger']
def spec(i):
 return [row(n,[B,TL],[gun,NL],[ids[(j+1)%6],ids[(j+3)%6] if j>=3 else 'terran_marine'],'Front line or missile escort comparison against common infantry, anti-line walker and armor. Contact and ranged delivery differ. No assumed matchup for an unspecified specialty. Orc Grunt historical opponent Marine. Distinguish promotions.') for j,n in enumerate(ids)]
builtins.exec(inspect.getsource(check).replace('1223','1340').replace('integration-03','integration-04').replace('integration03_rules','integration04_rules'),globals())
if __name__=='__main__':check(23,'save'in sys.argv)
