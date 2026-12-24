from compact06 import *
import inspect,builtins
code=inspect.getsource(combine).replace('rifle-escort-06','rifle-escort-07').replace('rifle-escort-05','rifle-escort-04')
builtins.exec(code,globals());combine()
