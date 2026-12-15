import numpy as np

def predict_trend(scores):
    if len(scores)<3: return {'trend':'Insufficient data','projected_score':None,'slope':None,'scores':scores}
    x=np.arange(len(scores)); slope,intercept=np.polyfit(x,np.asarray(scores,dtype=float),1); projected=float(np.clip(slope*len(scores)+intercept,0,100))
    label='Deteriorating' if slope>1.5 else 'Improving' if slope < -1.5 else 'Stable'
    return {'trend':label,'projected_score':round(projected,1),'slope':round(float(slope),2),'scores':scores,'caveat':'Linear projection from limited assessment history; not a guarantee.'}
