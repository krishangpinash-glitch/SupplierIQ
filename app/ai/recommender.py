def recommend(data, result):
    actions=[]
    certs=data.get('certificates',{})
    for cert in ('IATF 16949','ISO 9001'):
        if not certs.get(cert,False): actions.append({'action':f'Request {cert} certificate','reason':'Mandatory certification is missing or expired; this hard flag forces High Risk.','estimated_reduction':40})
    if data.get('complaint_count',0)>=3: actions.append({'action':'Schedule a quality audit','reason':f"{data['complaint_count']} complaints were recorded in the latest assessment.",'estimated_reduction':10 if data['complaint_count']<=4 else 10})
    if data.get('on_time_delivery_pct',100)<85: actions.append({'action':'Agree a delivery improvement plan','reason':'On-time delivery is below 85%.','estimated_reduction':12 if data['on_time_delivery_pct']>=70 else 25})
    if data.get('has_gst',False) is False: actions.append({'action':'Request GST registration','reason':'GST evidence is missing.','estimated_reduction':20})
    if data.get('has_licence',False) is False: actions.append({'action':'Request business licence','reason':'Business licence evidence is missing.','estimated_reduction':20})
    if not actions: actions.append({'action':'Continue routine monitoring','reason':'No immediate rule-based remediation was identified.','estimated_reduction':0})
    return actions
