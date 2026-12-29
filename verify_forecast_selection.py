"""Rerun the full historical experiment and compare committed numerical results."""
import json
import math
from pathlib import Path
from forecast_selection import load_fixture, run

def compare(a,b,path="root"):
    if isinstance(a,dict) and isinstance(b,dict):
        if a.keys()!=b.keys(): raise AssertionError(f"keys differ at {path}")
        for k in a: compare(a[k],b[k],f"{path}.{k}")
    elif isinstance(a,list) and isinstance(b,list):
        if len(a)!=len(b): raise AssertionError(f"length differs at {path}")
        for i,(x,y) in enumerate(zip(a,b)): compare(x,y,f"{path}[{i}]")
    elif type(a) is type(b) and isinstance(a,float):
        if not math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-8): raise AssertionError(f"numeric mismatch at {path}")
    elif a!=b: raise AssertionError(f"value differs at {path}")

if __name__=="__main__":
    path=Path(__file__).with_name("forecast_selection_results.json")
    result=run(load_fixture())
    compare(json.loads(path.read_text()),result)
    print(f"Reproduced {result['forecasts']} forecasts and {result['interval_forecasts']} intervals")
