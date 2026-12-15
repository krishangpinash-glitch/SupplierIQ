from app.ai.rag import chunk_text, retrieve_passages, grounded_fallback


def test_chunk_text_empty_and_short():
    assert chunk_text('') == []
    assert chunk_text('A short policy sentence.') == ['A short policy sentence.']


def test_chunk_text_overlaps_and_covers_content():
    text = ('Supplier quality policy requires documented corrective action. ' * 45)
    chunks = chunk_text(text, max_chars=300, overlap=60)
    assert len(chunks) > 1
    assert all(chunks)
    assert 'corrective action' in ' '.join(chunks)


def test_retrieval_returns_relevant_passage_first():
    chunks = [
        {'title': 'Quality SOP', 'content': 'IATF 16949 automotive quality management certification is mandatory.'},
        {'title': 'Travel policy', 'content': 'Employees should book travel in advance.'},
    ]
    found = retrieve_passages('IATF 16949 certification requirement', chunks)
    assert found
    assert found[0]['title'] == 'Quality SOP'
    assert found[0]['relevance'] > 0


def test_retrieval_is_empty_for_unknown_question():
    assert retrieve_passages('volcanic geology', [{'content': 'GST registration is required.'}]) == []


def test_fallback_cites_source_names_and_is_honest_when_empty():
    answer = grounded_fallback('What is required?', [{'title': 'Supplier SOP', 'content': 'GST registration is mandatory.'}])
    assert '[S1]' in answer and 'Supplier SOP' in answer
    empty = grounded_fallback('What is required?', [])
    assert 'couldn\'t find supporting material' in empty
