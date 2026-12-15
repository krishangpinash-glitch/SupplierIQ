from __future__ import annotations
import hashlib
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import current_user
from werkzeug.utils import secure_filename
from ..extensions import db
from ..models import KnowledgeSource, KnowledgeChunk
from ..decorators import roles_required
from ..ai.rag import chunk_text

bp = Blueprint('knowledge', __name__, url_prefix='/knowledge')
ALLOWED = {'.txt', '.md', '.csv', '.pdf'}

def extract_text(path: Path, suffix: str) -> str:
    if suffix in {'.txt', '.md', '.csv'}:
        return path.read_text(encoding='utf-8-sig', errors='replace')
    if suffix == '.pdf':
        try:
            from pypdf import PdfReader
            return '\n'.join(page.extract_text() or '' for page in PdfReader(str(path)).pages)
        except ImportError as exc:
            raise ValueError('PDF indexing needs pypdf. Install requirements.txt again.') from exc
    raise ValueError('Unsupported file type.')

@bp.get('/')
@roles_required('admin','procurement_manager')
def index():
    sources = KnowledgeSource.query.order_by(KnowledgeSource.created_at.desc()).all()
    return render_template('knowledge.html', sources=sources)

@bp.post('/upload')
@roles_required('admin','procurement_manager')
def upload():
    item = request.files.get('file')
    if not item or not item.filename:
        flash('Choose a policy, SOP, or supplier evidence file.', 'warning')
        return redirect(url_for('knowledge.index'))
    filename = secure_filename(item.filename)
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED:
        flash('Supported formats: PDF, TXT, Markdown, and CSV.', 'danger')
        return redirect(url_for('knowledge.index'))
    folder = Path(current_app.instance_path) / 'knowledge_uploads'
    folder.mkdir(parents=True, exist_ok=True)
    stored = folder / (hashlib.sha256((filename + str(item.content_length)).encode()).hexdigest()[:16] + suffix)
    item.save(stored)
    try:
        content = extract_text(stored, suffix).strip()
        if not content:
            raise ValueError('No extractable text was found in this file.')
        if len(content) > 2_000_000:
            raise ValueError('Extracted text is too large (2 MB maximum).')
        digest = hashlib.sha256(content.encode('utf-8')).hexdigest()
        if KnowledgeSource.query.filter_by(content_hash=digest).first():
            raise ValueError('This exact document is already indexed.')
        source = KnowledgeSource(title=Path(filename).stem.replace('_',' ').title(), filename=filename, content_type=item.mimetype or 'text/plain', content_hash=digest, created_by=current_user.id)
        db.session.add(source); db.session.flush()
        for i, text in enumerate(chunk_text(content)):
            db.session.add(KnowledgeChunk(source_id=source.id, chunk_index=i, content=text))
        db.session.commit()
        flash(f'Indexed {filename}: {len(source.chunks)} searchable chunks created.', 'success')
    except Exception as exc:
        db.session.rollback()
        stored.unlink(missing_ok=True)
        flash(str(exc), 'danger')
    return redirect(url_for('knowledge.index'))
