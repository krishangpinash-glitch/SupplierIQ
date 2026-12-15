"""Pure, explainable hybrid risk engine. No Flask imports."""
from .features import extract_features

def classify(score, low=30, high=60):
    return 'Low' if score < low else ('Medium' if score < high else 'High')

def rule_assessment(data, thresholds=None):
    thresholds = thresholds or {'low': 30, 'high': 60}
    reasons, hard_flags, score = [], [], 0
    docs = data.get('documents', {})
    certs = data.get('certificates', {})
    for cert in ('IATF 16949', 'ISO 9001'):
        valid = certs.get(cert, docs.get(cert, False))
        if not valid:
            score += 40; hard_flags.append(f'Missing or expired {cert}')
            reasons.append({'factor': cert, 'points': 40, 'sentence': f'{cert} is missing or expired: +40 risk points (hard flag).'})
    for key, label, pts in [('has_gst','GST registration',20), ('has_licence','Business licence',20)]:
        if not data.get(key, docs.get(label, False)):
            score += pts; reasons.append({'factor': label, 'points': pts, 'sentence': f'{label} is missing: +{pts} risk points.'})
    complaints = int(data.get('complaint_count', 0))
    cp = 0 if complaints == 0 else 10 if complaints <= 2 else 20 if complaints <= 4 else 30
    score += cp
    if cp: reasons.append({'factor':'Quality complaints','points':cp,'sentence':f'{complaints} quality complaints recorded: +{cp} risk points.' + (' Repeated complaints.' if complaints >= 5 else '')})
    delivery = float(data.get('on_time_delivery_pct', 0)); dp = -5 if delivery >= 95 else 0 if delivery >= 85 else 12 if delivery >= 70 else 25
    score += dp
    reasons.append({'factor':'On-time delivery','points':dp,'sentence':f'Delivery on-time rate is {delivery:g}%: {dp:+d} risk points.'})
    quality = int(data.get('quality_rating', 1)); qp = -5 if quality >= 4 else 5 if quality == 3 else 15
    score += qp; reasons.append({'factor':'Quality rating','points':qp,'sentence':f'Quality rating is {quality}/5: {qp:+d} risk points.'})
    financial = int(data.get('financial_stability', 1)); fp = -3 if financial >= 4 else 3 if financial == 3 else 15
    score += fp; reasons.append({'factor':'Financial stability','points':fp,'sentence':f'Financial stability is {financial}/5: {fp:+d} risk points.'})
    compliance = data.get('compliance_status', 'Partially Compliant')
    comp = {'Compliant':-5,'Partially Compliant':12,'Non-Compliant':30}.get(compliance,12)
    score += comp; reasons.append({'factor':'Compliance','points':comp,'sentence':f'Compliance status is {compliance}: {comp:+d} risk points.'})
    if compliance == 'Non-Compliant': hard_flags.append('Non-Compliant status')
    complete = all(data.get(k, docs.get(v, False)) for k,v in [('has_gst','GST registration'),('has_licence','Business licence')]) and all(certs.get(c, docs.get(c, False)) for c in ('IATF 16949','ISO 9001'))
    good = delivery >= 95 and quality >= 4 and complaints <= 1 and compliance == 'Compliant'
    if complete and good:
        score -= 10; reasons.append({'factor':'Complete documentation and performance','points':-10,'sentence':'Complete mandatory documentation and good performance earn a -10 bonus.'})
    raw = score; score = max(0, min(100, score))
    return {'rule_score':float(score),'raw_rule_score':float(raw),'rule_level':classify(score, thresholds['low'], thresholds['high']),'reasons':reasons,'hard_flags':hard_flags,'complete_documentation':complete}

def hybrid_assessment(data, predictor=None, thresholds=None, ml_enabled=True, blend_weights=None):
    thresholds = thresholds or {'low':30,'high':60}; weights = blend_weights or {'rule':.6,'ml':.4}
    rule = rule_assessment(data, thresholds)
    probabilities = {'Low':1.0,'Medium':0.0,'High':0.0}; ml_score = rule['rule_score']; confidence = 1.0
    if ml_enabled and predictor is not None:
        try:
            p = predictor.predict_proba([extract_features(data)])[0]
            classes = list(predictor.classes_); probabilities = {c:float(p[classes.index(c)]) for c in ('Low','Medium','High')}
            ml_score = 100 * (0*probabilities['Low'] + .5*probabilities['Medium'] + probabilities['High'])
            confidence = max(probabilities.values())
        except Exception: pass
    final = weights['rule']*rule['rule_score'] + weights['ml']*ml_score if ml_enabled and predictor is not None else rule['rule_score']
    final = max(0, min(100, final)); level = classify(final, thresholds['low'], thresholds['high'])
    if rule['hard_flags']: level = 'High'
    disagreement = ml_enabled and predictor is not None and classify(ml_score, thresholds['low'], thresholds['high']) != rule['rule_level']
    return {**rule,'ml_score':float(ml_score),'final_score':float(final),'risk_level':level,'confidence':float(confidence),'probabilities':probabilities,'low_confidence':confidence < .6 or disagreement,'hard_flag_override':bool(rule['hard_flags']),'model_version':getattr(predictor,'model_version','synthetic-gbc') if predictor else 'rule-only','blend_weights':weights}
