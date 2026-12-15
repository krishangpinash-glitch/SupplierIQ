import json
from flask import Blueprint, request, jsonify, abort
from flask_login import current_user
from ..models import Supplier, Assessment, Setting
from ..decorators import roles_required
from ..ai.risk_engine import hybrid_assessment
from ..ai.train import load_model
from ..ai.nl_search import parse_query, validate_filters
bp=Blueprint('ai_api',__name__,url_prefix='/api')
@bp.post('/simulate')
@roles_required('admin','procurement_manager')
def simulate():
    data=request.get_json(silent=True) or {}; model=load_model(); enabled=(Setting.query.get('ml_enabled').value!='false') if Setting.query.get('ml_enabled') else True
    result=hybrid_assessment(data,model,ml_enabled=enabled); return jsonify(result)
@bp.post('/assistant')
@roles_required('admin','procurement_manager')
def assistant():
    q=(request.get_json(silent=True) or {}).get('query',''); filters=validate_filters(parse_query(q)); return jsonify({'filters':filters})
@bp.get('/model-card')
@roles_required('admin')
def model_card_api():
    try:
        with open('models/metadata.json') as f:return jsonify(json.load(f))
    except Exception:return jsonify({'error':'Model metadata unavailable'}),404
@bp.post('/retrain')
@roles_required('admin')
def retrain():
    from ..ai.train import train_model
    _,metrics=train_model(); return jsonify(metrics)


@bp.post('/copilot')
@roles_required('admin','procurement_manager')
def copilot():
    """Grounded procurement copilot: retrieve indexed passages, then optionally call an LLM."""
    from ..models import KnowledgeChunk, KnowledgeSource
    from ..ai.rag import retrieve_passages
    from ..ai.llm import generate_grounded_answer
    data=request.get_json(silent=True) or {}
    question=str(data.get('question','')).strip()[:1200]
    if not question:
        return jsonify({'error':'Ask a question first.'}),400
    chunks=[]
    for row in KnowledgeChunk.query.join(KnowledgeSource).order_by(KnowledgeChunk.id.desc()).limit(1500).all():
        chunks.append({'content':row.content,'title':row.source.title,'filename':row.source.filename,'source_id':row.source.id,'chunk_id':row.id})
    passages=retrieve_passages(question,chunks,top_k=5)
    answer,provider=generate_grounded_answer(question,passages)
    return jsonify({'answer':answer,'provider':provider,'sources':[{'title':x.get('title','Knowledge source'),'filename':x.get('filename',''),'relevance':x.get('relevance',0),'source_id':x.get('source_id')} for x in passages], 'grounded':bool(passages)})
