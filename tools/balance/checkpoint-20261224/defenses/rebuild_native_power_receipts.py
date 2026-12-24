import importlib.util,pathlib,sys
p=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('native',p/'powered_asset_native_gdi.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
plan,_=m.h.read_plan(p/'asset-plan-native-gdi-baseline-r2')
records=plan['batches'][0]['records']
m.add_native_power_receipts(p/'native-gdi-baseline-93102',records)
print('merged native power receipts into asset_receipts.json')
