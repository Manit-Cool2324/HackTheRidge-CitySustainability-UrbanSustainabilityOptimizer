"""Mixed-integer model. All environmental coefficients are illustrative."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint

ROOT = Path(__file__).parent
DIMS = ['heat', 'water', 'bio', 'energy']
LABELS = ['Urban heat', 'Stormwater', 'Biodiversity', 'Energy efficiency']

def load_data():
    return (pd.read_csv(ROOT/'data/neighbourhoods.csv'), pd.read_csv(ROOT/'data/interventions.csv'))

def optimize(zones, actions, budget, weights, equity_weight=0.15, equity_floor=0.25, threshold=60):
    n,m=len(zones),len(actions)
    if budget < 0 or not 0 <= equity_floor <= 1 or equity_weight < 0:
        raise ValueError('Invalid budget or equity setting')
    w=np.asarray(weights,dtype=float)
    if len(w)!=4 or np.any(w<0) or w.sum()+equity_weight<=0:
        raise ValueError('Choose at least one nonzero priority')
    risks=zones[DIMS].to_numpy(float)
    equity=zones.equity.to_numpy(float)/100
    # Higher need increases the potential benefit of a given intervention.
    benefits=risks[:,None,:]/100 * actions[DIMS].to_numpy(float)[None,:,:]
    costs=np.tile(actions.cost.to_numpy(float),n)
    caps=np.tile(actions.capacity.to_numpy(float),n)
    vulnerable=np.repeat(zones.equity.to_numpy()>=threshold,m)
    # y[i,d] is realized risk reduction, capped by baseline need.
    # x[i,j] is integer quantity. y is continuous.
    nx=n*m; ny=n*4; size=nx+ny
    objective=np.zeros(size)
    objective[nx:]=-((w[None,:]+equity_weight*equity[:,None]/4)/(w.sum()+equity_weight)).ravel()
    rows=[]; upper=[]
    def add(xrow, bound, yrow=None):
        rows.append(np.r_[xrow,np.zeros(ny) if yrow is None else yrow]); upper.append(bound)
    add(costs,budget)
    add(costs*(equity_floor-vulnerable.astype(float)),0)
    # Green, cool and solar roofs share limited roof sites.
    roof=actions.name.isin(['Green roof','Cool roof','Solar installation']).to_numpy(float)
    for i in range(n):
        r=np.zeros(nx); r[i*m:(i+1)*m]=roof; add(r,24)
        for d in range(4):
            r=np.zeros(nx); r[i*m:(i+1)*m]=-benefits[i,:,d]
            yr=np.zeros(ny); yr[i*4+d]=1; add(r,0,yr)
    # Tiny spend penalty breaks ties in favor of lower cost.
    objective[:nx]=costs*1e-9
    result=milp(objective, integrality=np.r_[np.ones(nx),np.zeros(ny)],
        bounds=Bounds(np.zeros(size),np.r_[caps,risks.ravel()]),
        constraints=LinearConstraint(np.array(rows),-np.inf,np.array(upper)),
        options={'time_limit':8,'mip_rel_gap':0.01})
    if result.x is None:
        raise RuntimeError('Solver returned no feasible plan: '+result.message)
    x=np.rint(result.x[:nx]).astype(int).reshape(n,m)
    actual=np.minimum(risks,np.einsum('ij,ijd->id',x,benefits))
    plan=[]
    for i,j in zip(*np.nonzero(x)):
        a=actions.iloc[j]; z=zones.iloc[i]
        plan.append({'Neighbourhood':z['name'],'Intervention':a['name'],'Quantity':int(x[i,j]),'Unit':a.unit,'Cost (CAD)':int(x[i,j]*a.cost)})
    plan=pd.DataFrame(plan,columns=['Neighbourhood','Intervention','Quantity','Unit','Cost (CAD)'])
    spend=int((x*actions.cost.to_numpy()).sum())
    priority_spend=int((x[zones.equity.to_numpy()>=threshold]*actions.cost.to_numpy()).sum())
    return {'plan':plan,'spend':spend,'priority_spend':priority_spend,'before':risks,'after':risks-actual,'reduction':actual,'counts':x,'status':result.message,'optimal':result.status==0,'gap':getattr(result,'mip_gap',None)}
