from buffer14 import *
import inspect,builtins
ids=['cabal_spidercnc4','tkm_stryker','ordos_combatautoguntank','terran_goliath','ixian_ixcombatsiege','tkm_zaza']
def spec(i):
 assert i==21
 return [row(n,[GL,TL,B]+([NL]if j==0 else[]),([G1]if j==0 else[NL,G1]),[ids[(j+1)%6]],'Compare stock infantry pressure and exposure to one launcher plus Medium armor. Spider also claims vehicles. Launcher is mutual pressure only. Matched escort-class spending. Keep AA, point-blank artillery and siege duties distinct.')for j,n in enumerate(ids)]
builtins.exec(inspect.getsource(check).replace('1223','1340').replace('integration-03','integration-04').replace('integration03_rules','integration04_rules'),globals())
if __name__=='__main__':check(21,'save'in sys.argv)
