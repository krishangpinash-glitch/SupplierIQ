import numpy as np
from .features import extract_features

def detect_anomaly(data, model=None):
    reasons=[]
    if float(data.get('on_time_delivery_pct',0))>=99 and int(data.get('complaint_count',0))>=5: reasons.append('Near-perfect delivery conflicts with a high complaint count.')
    if int(data.get('years_in_business',5))<=1 and float(data.get('on_time_delivery_pct',0))==100 and int(data.get('quality_rating',0))==5: reasons.append('Brand-new supplier has a perfect performance profile.')
    if model is not None:
        try:
            if model.predict([extract_features(data)])[0] == -1: reasons.append('Assessment differs materially from the synthetic training distribution.')
        except Exception: pass
    return {'detected':bool(reasons),'reasons':reasons}
