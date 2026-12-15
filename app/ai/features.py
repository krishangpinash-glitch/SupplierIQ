import numpy as np
CATEGORIES = ['Raw Materials', 'Spare Parts', 'Electronic Components', 'Logistics', 'Other']
FEATURES = ['on_time_delivery_pct','quality_rating','complaint_count','financial_stability','compliance_score','has_gst','has_licence','valid_mandatory_certs_count','expired_certs_count','years_in_business'] + [f'category_{c}' for c in CATEGORIES]

def extract_features(data):
    compliance = {'Compliant': 2, 'Partially Compliant': 1, 'Non-Compliant': 0}.get(data.get('compliance_status'), int(data.get('compliance_score', 1)) if str(data.get('compliance_score','')).isdigit() else 1)
    certs = data.get('certificates', {})
    if isinstance(certs, dict):
        mandatory = [certs.get('IATF 16949', False), certs.get('ISO 9001', False)]
        valid_count = sum(bool(x) for x in mandatory)
        expired = int(data.get('expired_certs_count', 0))
    else: valid_count, expired = int(data.get('valid_mandatory_certs_count', 0)), int(data.get('expired_certs_count', 0))
    row = [float(data.get('on_time_delivery_pct', 0)), int(data.get('quality_rating', 1)), int(data.get('complaint_count', 0)), int(data.get('financial_stability', 1)), compliance, int(bool(data.get('has_gst', False))), int(bool(data.get('has_licence', False))), valid_count, expired, int(data.get('years_in_business', 1))]
    category = data.get('category', 'Other')
    row += [int(category == c) for c in CATEGORIES]
    return np.asarray(row, dtype=float)

def feature_dict(data): return dict(zip(FEATURES, extract_features(data).tolist()))
