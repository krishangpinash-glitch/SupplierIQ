import numpy as np
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from .features import extract_features

def similar_suppliers(target, candidates, limit=3):
    rows=[s for s in candidates if s.get('id')!=target.get('id') and s.get('category')==target.get('category')]
    if not rows: rows=[s for s in candidates if s.get('id')!=target.get('id')]
    if not rows:return []
    X=np.vstack([extract_features(s) for s in rows]+[extract_features(target)])
    scaled=StandardScaler().fit_transform(X); nn=NearestNeighbors(n_neighbors=min(limit,len(rows))).fit(scaled[:-1])
    distances,indices=nn.kneighbors(scaled[-1:]); return [{'id':rows[i].get('id'),'name':rows[i].get('name'),'risk_level':rows[i].get('risk_level'),'status':rows[i].get('status'),'distance':float(d)} for d,i in zip(distances[0],indices[0])]
