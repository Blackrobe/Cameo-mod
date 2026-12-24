from buffer14 import *
import inspect,builtins
ids=['td_nod_buggy','terran_vulture','japan_archermaiden','ra2_soviets_conscript','japan_imperialscoutsman','light_inf']
def spec(i):
 return [row(n,[B,'wc2_orcs_grunt','ts_gdi_lightinfantry'],[gun,'tkm_technical'],[ids[(j+1)%6]],'Anti-line and launcher suppression, Grunt approach check. Gun Walker vs infantry only as expected counter, other vehicle duels diagnostic, no price credit from speed or AA potential.')for j,n in enumerate(ids)]
builtins.exec(inspect.getsource(check).replace('1223','1340').replace('integration-03','integration-04').replace('integration03_rules','integration04_rules'),globals())
if __name__=='__main__':check(24,'save'in sys.argv)
