"""Seven public monthly retail series: validation-selected models and matured intervals."""
from __future__ import annotations
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev

ROOT=Path(__file__).resolve().parent
START=1994
HORIZONS=(1,3,6,12)
VALID_START=(2010-START)*12
VALID_END=(2014-START)*12  # exclusive; complete 2014 target embargo
TEST_START=(2015-START)*12
TEST_END=(2025-START)*12
ALPHAS=(0.001,0.01,0.1,1.0)
HOLT_PARAMS=((0.2,0.05),(0.5,0.1),(0.8,0.2))
METHODS=("last","seasonal_naive","mean3","drift24","holt_damped","ridge_direct")
MIN_CAL=24
CAL_WIDTH=36
Q=0.90
MAX_LOG_RATIO=math.log(3)
KEYS=("apparel","electronics","food_services","furniture","gasoline","grocery","nonstore")

def load_fixture(path=ROOT / "data" / "census_categories.json"):
    path=Path(path)
    data=json.loads(path.read_text(encoding="utf-8"))
    if data["start"]!="1994-01" or data["end"]!="2024-12" or set(data["series"])!=set(KEYS):
        raise ValueError("unexpected dataset")
    out={}
    for k in KEYS:
        rows=data["series"][k]["annual_rows"]
        if [row[0] for row in rows]!=list(range(1994,2025)):
            raise ValueError("bad year order")
        if any(len(vals)!=12 or any(type(v) is not int or v<=0 for v in vals) for _,vals in rows):
            raise ValueError("missing months or invalid value")
        out[k]=[v for _,vals in rows for v in vals]
    return out

def features(logs,o):
    if o<24: raise ValueError("history too short")
    return tuple([logs[o]-logs[o-lag] for lag in (1,3,6,12,24)] +
                 [pstdev(logs[j]-logs[j-1] for j in range(o-5,o+1))])

def linear_solve(a,b):
    # Small positive-definite system; pivoted elimination avoids dependencies.
    mat=[list(row)+[v] for row,v in zip(a,b)]
    n=len(mat)
    for i in range(n):
        p=max(range(i,n),key=lambda j:abs(mat[j][i]))
        if abs(mat[p][i])<1e-14:
            raise ValueError("singular regularized system")
        mat[i],mat[p]=mat[p],mat[i]
        div=mat[i][i]
        mat[i]=[v/div for v in mat[i]]
        for j in range(n):
            if j==i: continue
            v=mat[j][i]
            mat[j]=[x-v*y for x,y in zip(mat[j],mat[i])]
    return [row[-1] for row in mat]

class RidgeHistory:
    """Sufficient statistics updated only when a training target has matured."""
    def __init__(self,values,horizon):
        self.values=values
        self.logs=[math.log(v) for v in values]
        self.h=horizon
        self.n=0
        self.last=23
        self.dim=6
        self.sx=[0.0]*self.dim
        self.sxx=[[0.0]*self.dim for _ in range(self.dim)]
        self.sy=0.0
        self.sxy=[0.0]*self.dim
        self.f={o:features(self.logs,o) for o in range(24,len(values))}
    def advance(self,origin):
        if origin-self.h<self.last:
            raise ValueError("cannot reverse history")
        while self.last < origin-self.h:
            self.last+=1
            o=self.last
            x=self.f[o]
            y=self.logs[o+self.h]-self.logs[o]
            self.n+=1
            self.sy+=y
            for i,xi in enumerate(x):
                self.sx[i]+=xi
                self.sxy[i]+=xi*y
                for j,xj in enumerate(x):
                    self.sxx[i][j]+=xi*xj
    def predict(self,origin,alpha):
        if self.last!=origin-self.h or self.n<24 or alpha<=0:
            raise ValueError("training targets not matured, insufficient rows, or invalid penalty")
        n=self.n
        mx=[v/n for v in self.sx]
        my=self.sy/n
        sd=[max(1e-8,math.sqrt(max(0,self.sxx[i][i]/n-mx[i]**2))) for i in range(self.dim)]
        cov=[[((self.sxx[i][j]/n-mx[i]*mx[j])/(sd[i]*sd[j]) + (alpha if i==j else 0))
              for j in range(self.dim)] for i in range(self.dim)]
        rhs=[(self.sxy[i]/n-mx[i]*my)/sd[i] for i in range(self.dim)]
        coef=linear_solve(cov,rhs)
        x=self.f[origin]
        z=my+sum(b*(v-m)/s for b,v,m,s in zip(coef,x,mx,sd))
        clipped=min(MAX_LOG_RATIO,max(-MAX_LOG_RATIO,z))
        return self.values[origin]*math.exp(clipped), int(clipped!=z)

def holt(history,h,params):
    alpha,beta=params
    # Fixed window and log-scale damped trend, initialized without any future data.
    z=[math.log(v) for v in history[-60:]]
    level=z[0]
    trend=z[1]-z[0]
    phi=.9
    for v in z[1:]:
        new=alpha*v+(1-alpha)*(level+phi*trend)
        trend=beta*(new-level)+(1-beta)*phi*trend
        level=new
    forecast=level+trend*sum(phi**i for i in range(1,h+1))
    shift=forecast-z[-1]
    clipped=min(MAX_LOG_RATIO,max(-MAX_LOG_RATIO,shift))
    return history[-1]*math.exp(clipped),int(clipped!=shift)

def baseline(history,h):
    last=history[-1]
    return {"last":last,"seasonal_naive":history[-(13-h)],"mean3":mean(history[-3:]),
            "drift24":max(1,last+h*(last-history[-24])/23)}

def empirical_radius(residuals,q=Q):
    if len(residuals)<MIN_CAL: return None
    values=sorted(residuals[-CAL_WIDTH:])
    idx=min(len(values)-1,math.ceil((len(values)+1)*q)-1)
    return values[idx]

def phase(target):
    year=START+target//12
    if year<2020: return "2015-2019"
    if year<2022: return "2020-2021"
    return "2022-2024"

def calendar_evaluation(values,h):
    if h not in HORIZONS or len(values)!=TEST_END: raise ValueError("unexpected series length or horizon")
    ridge=RidgeHistory(values,h)
    selection=defaultdict(list)
    for target in range(VALID_START,VALID_END):
        origin=target-h
        ridge.advance(origin)
        for a in ALPHAS:
            pred,_=ridge.predict(origin,a)
            selection["ridge",a].append(abs(values[target]-pred))
        for params in HOLT_PARAMS:
            pred,_=holt(values[:origin+1],h,params)
            selection["holt",params].append(abs(values[target]-pred))
    alpha=min(ALPHAS,key=lambda a:mean(selection["ridge",a]))
    params=min(HOLT_PARAMS,key=lambda p:mean(selection["holt",p]))
    output=[]
    pending=defaultdict(list)
    mature=defaultdict(list)
    # 2014 targets excluded to ensure every test origin is after all tuning targets.
    for target in range(TEST_START,TEST_END):
        origin=target-h
        assert origin>=VALID_END
        ridge.advance(origin)
        preds={k:(v,0) for k,v in baseline(values[:origin+1],h).items()}
        preds["ridge_direct"]=ridge.predict(origin,alpha)
        preds["holt_damped"]=holt(values[:origin+1],h,params)
        for method,(yhat,clipped) in preds.items():
            while pending[method] and pending[method][0][0]<=origin:
                mature[method].append(pending[method].pop(0)[1])
            radius=empirical_radius(mature[method])
            y=values[target]
            lower=upper=None
            if radius is not None:
                lower=yhat*math.exp(-radius)
                upper=yhat*math.exp(radius)
            output.append({"target":target,"origin":origin,"method":method,"y":y,"yhat":yhat,
                           "lo":lower,"hi":upper,"n_cal":min(CAL_WIDTH,len(mature[method])),"clipped":clipped})
            pending[method].append((target,abs(math.log(y/yhat))))
    return {"ridge_alpha":alpha,"holt_parameters":list(params)},output

def score(rows):
    y=[r["y"] for r in rows]
    p=[r["yhat"] for r in rows]
    errs=[a-b for a,b in zip(y,p)]
    interval=[r for r in rows if r["lo"] is not None]
    def interval_score(r):
        lo,hi,v=r["lo"],r["hi"],r["y"]
        return ((hi-lo)+2/(1-Q)*(max(0,lo-v)+max(0,v-hi)))/v
    return {"n":len(rows),"mae":mean(map(abs,errs)),"rmse":math.sqrt(mean(e*e for e in errs)),
            "bias_actual_minus_forecast":mean(errs),"clip_count":sum(r["clipped"] for r in rows),
            "n_intervals":len(interval),
            "coverage":mean(r["lo"]<=r["y"]<=r["hi"] for r in interval) if interval else None,
            "mean_relative_width":mean((r["hi"]-r["lo"])/r["y"] for r in interval) if interval else None,
            "mean_relative_interval_score":mean(interval_score(r) for r in interval) if interval else None}

def run(data):
    cells=[]
    selected=[]
    for name in KEYS:
        for h in HORIZONS:
            s,rows=calendar_evaluation(data[name],h)
            selected.append({"series":name,"horizon":h,**s})
            groups=defaultdict(list)
            for row in rows: groups[phase(row["target"]),row["method"]].append(row)
            for (p,m),v in sorted(groups.items()):
                metrics=score(v)
                naive=score(groups[p,"last"])["mae"]
                cells.append({"series":name,"horizon":h,"phase":p,"method":m,
                              "relative_mae":metrics["mae"]/naive if naive else None,**metrics})
    summary=[]
    for p in ("2015-2019","2020-2021","2022-2024"):
        for method in METHODS:
            chosen=[r for r in cells if (r["phase"],r["method"])==(p,method)]
            intervals=[r for r in chosen if r["n_intervals"]]
            summary.append({"phase":p,"method":method,"cells":len(chosen),
                            "mean_relative_mae":mean(r["relative_mae"] for r in chosen if r["relative_mae"] is not None),
                            "point_forecasts":sum(r["n"] for r in chosen),
                            "interval_forecasts":sum(r["n_intervals"] for r in chosen),
                            "macro_coverage":mean(r["coverage"] for r in intervals) if intervals else None,
                            "macro_relative_interval_score":mean(r["mean_relative_interval_score"] for r in intervals) if intervals else None})
    return {"design":{"validation_targets":"2010-01 through 2013-12","embargo_targets":"2014","test_targets":"2015-01 through 2024-12",
                      "horizons":list(HORIZONS),"min_calibration_residuals":MIN_CAL,"max_calibration_residuals":CAL_WIDTH},
            "observations":sum(map(len,data.values())),"forecasts":sum(r["n"] for r in cells),
            "interval_forecasts":sum(r["n_intervals"] for r in cells),"clipped":sum(r["clip_count"] for r in cells),
            "selection":selected,"summary":summary,"cells":cells}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=ROOT/"data"/"census_categories.json")
    p.add_argument("--summary-only",action="store_true")
    args=p.parse_args()
    result=run(load_fixture(args.data))
    if args.summary_only: result.pop("cells")
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=="__main__": main()
