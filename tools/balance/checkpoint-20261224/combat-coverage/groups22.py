from buffer14 import *
import inspect,builtins
ids=['cabal_heavyreaper','japan_chihaheavytank','ordos_dustdrone','zerg_goremaw','japan_shrineminitank','tkm_t72m']
def spec(i):
 assert i==22
 return [row(n,['td_gdi_humvee',NL,'ts_gdi_titan'],[B,'ts_nod_rocketinfantry'],[ids[(j+1)%6]],'Scout, Medium, Heavy and two anti-vehicle launcher lines. Compare-priced peer without presuming a mirror winner. Isolate promotions. No anti-air, regeneration or alternate upgrade credit.')for j,n in enumerate(ids)]
builtins.exec(inspect.getsource(check).replace('1223','1340').replace('integration-03','integration-04').replace('integration03_rules','integration04_rules'),globals())
if __name__=='__main__':check(22,'save'in sys.argv)
