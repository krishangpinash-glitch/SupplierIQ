# Intelligent Supplier Due Diligence & Risk Assessment System

A fully offline-capable Flask application for supplier onboarding, certificate checks, explainable risk scoring, procurement decisions and portfolio monitoring. The model is trained on deterministic synthetic data; it is a student/demo implementation and must be validated against real procurement history before production use.

## Features mapped to the eight workflow requirements

| Requirement | Implementation |
|---|---|
| 1. Secure login and roles | Flask-Login sessions, Werkzeug password hashes, CSRF, 30-minute inactivity timeout, admin/manager route decorators, manager lifecycle. |
| 2. Supplier registration | Validated supplier form, unique registration number, category and location. |
| 3. Document verification | GST, business licence, ISO 9001, IATF 16949 and ISO 14001 register; expired certificates are invalid. |
| 4. Assessment history | Delivery, quality, complaints, financial stability and compliance; each assessment is retained. |
| 5. AI risk assessment | Hard compliance rules, Gradient Boosting blend, structured reasons, local occlusion drivers, confidence and narrative. |
| 6. Approval workflow | Pending, Approved, Rejected and Documents Requested; mandatory comments, high-risk confirmation and audit trail. |
| 7. Dashboard | KPI cards, Chart.js risk/status/category charts, high-risk and deteriorating lists. |
| 8. Search and reporting | Text/category/risk/status/location filters, pagination and filtered CSV export; deterministic natural-language query assistant. |

## AI feature map

| AI feature | How it explains why a supplier received a classification |
|---|---|
| Hybrid risk engine | Weighted rule points blended with Gradient Boosting class probabilities; hard flags always force High. |
| XAI | Rule-by-rule explanations, occlusion-based top drivers, confidence and generated narrative. |
| Recommendations | Prioritised remediation actions with estimated score reductions. |
| What-if simulator | Recomputes hybrid score via `POST /api/simulate` without saving. |
| Anomaly/data quality | Detects contradictory performance patterns and warns for manual verification. |
| Trend prediction | Fits a linear trend to at least three historical assessment scores. |
| Similarity | Nearest-neighbour comparison using standardised supplier assessment features. |
| NL search | Offline keyword/synonym parser maps plain language to whitelisted ORM filters. |
| Model transparency | Admin model card with dataset, metrics, confusion matrix, feature importances and retraining. |

## Hybrid architecture

```mermaid
flowchart TD
  A[Supplier documents and assessment] --> B[Feature extraction]
  B --> C[Hard compliance rules]
  B --> D[Gradient Boosting classifier]
  C --> E[Rule score and reasons]
  D --> F[Class probabilities and ML score]
  E --> G[Weighted blend 60/40]
  F --> G
  G --> H{Hard flag?}
  H -->|Yes| I[Force High Risk]
  H -->|No| J[Apply configurable thresholds]
  I --> K[XAI explanation and confidence]
  J --> K
  K --> L[Recommendations and manager review]
  L --> M[Human approval decision and audit log]
```

Rule score is clamped to 0–100. ML score is `100 × (0 × P(Low) + 0.5 × P(Medium) + 1 × P(High))`. Default final score is `0.6 × rule_score + 0.4 × ml_score`. If ML is disabled, the rule score is used. Missing/expired IATF 16949 or ISO 9001 and Non-Compliant status are hard flags and always force High Risk. Default levels: Low below 30, Medium 30–59, High 60 or above. Admin can adjust thresholds and enable/disable ML, LLM summaries and anomaly checks.

### Rule table

| Factor | Rule | Points |
|---|---|---:|
| Mandatory IATF 16949 or ISO 9001 | Each missing/expired | +40 and hard flag |
| GST registration | Missing | +20 |
| Business licence | Missing | +20 |
| Quality complaints | 0 / 1–2 / 3–4 / 5+ | 0 / +10 / +20 / +30 |
| On-time delivery | ≥95 / 85–94 / 70–84 / below 70 | -5 / 0 / +12 / +25 |
| Quality rating | ≥4 / 3 / ≤2 | -5 / +5 / +15 |
| Financial stability | ≥4 / 3 / ≤2 | -3 / +3 / +15 |
| Compliance | Compliant / Partial / Non-Compliant | -5 / +12 / +30 and hard flag for Non-Compliant |
| Documentation and performance | All mandatory documentation and good performance | -10 |

## Setup

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Windows: copy .env.example .env
python -m app.ai.train
python seed.py
python run.py
```

Open http://127.0.0.1:5000. The first application startup automatically trains a model if `models/risk_model.joblib` is absent. Run tests with `pytest -q`.

### Demo credentials

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@12345` |
| Procurement manager | `manager1` | `Manager@123` |
| Procurement manager | `manager2` | `Manager@123` |

Change these credentials and set a strong `SECRET_KEY` before any non-demo deployment.

## Screenshots

- `docs/screenshots/dashboard.png` — dashboard screenshot placeholder.
- `docs/screenshots/supplier-detail.png` — supplier risk and explanation screenshot placeholder.
- `docs/screenshots/model-card.png` — model card screenshot placeholder.

## ER diagram

```mermaid
erDiagram
 USER ||--o{ ASSESSMENT : performs
 USER ||--o{ AUDIT_LOG : records
 SUPPLIER ||--o{ DOCUMENT : owns
 SUPPLIER ||--o{ ASSESSMENT : assessed
 SUPPLIER ||--o{ AUDIT_LOG : tracks
 USER { int id string username string role }
 SUPPLIER { int id string name string registration_number string category string status }
 DOCUMENT { int id int supplier_id string document_type boolean submitted date expiry_date }
 ASSESSMENT { int id int supplier_id float final_score string risk_level text explanation_json }
 AUDIT_LOG { int id int supplier_id int user_id string action text comment }
 SETTING { string key string value }
```

## Model training and metrics

Training creates 3,000 synthetic suppliers, applies 5% label perturbation, uses a fixed random seed, an 80/20 stratified holdout split and 5-fold stratified cross-validation. The model and IsolationForest are persisted under `models/`; metrics and feature importances are written to `models/metadata.json`. Run `python -m app.ai.train` to retrain. The admin-only Model Card page shows current metadata and offers a retrain action.

## Optional LLM summaries

The application works without an API key and uses a deterministic narrative template. To enable optional Anthropic polishing, install `anthropic`, set `ANTHROPIC_API_KEY` in `.env`, and enable LLM summaries in Admin → AI settings. The LLM receives only the anonymised structured numeric summary (no supplier identity or personal contact data), uses `claude-sonnet-4-6`, a 300-token limit and a five-second timeout. Any failure falls back to the local template. The optional SDK is not required for normal operation.

## AI governance and limitations

- AI is advisory only. Managers make every approval/rejection/request decision; there is no automated disposition.
- Hard compliance flags cannot be overridden by ML. High-risk approvals require explicit confirmation and a mandatory comment.
- Assessments and decisions retain the model version and score components in audit details.
- The current training corpus is synthetic and may not represent actual supplier behaviour, industry base rates or procurement policy. Validate and recalibrate on governed, representative real data before production.
- Confidence is a model probability proxy, not a guarantee of correctness. Rule/ML disagreement or confidence below 0.6 prompts manual review.
- The trend is a simple linear extrapolation and is not a forecast guarantee. The anomaly detector is a screening aid, not proof of fraud.
- Do not use this demo as the sole basis for a supplier award, suspension or other consequential decision.

## Future improvements

1. ML scoring trained and validated on real historical procurement outcomes, with drift monitoring and fairness review.
2. Email alerts for expiring certificates, deteriorating trends and pending manager actions.
3. Secure document uploads with OCR, signature checks and certificate issuer verification.
4. Stronger production deployment: migrations, rate limiting, MFA, security headers, encrypted backups and external audit retention.


## Interactive AI workspace and RAG copilot

The refreshed interface adds a responsive animated workspace, animated metric cards, a floating procurement copilot, quick prompt suggestions, and a searchable local knowledge base at `/knowledge`.

### Retrieval-augmented generation architecture

```mermaid
flowchart TD
  A[Policy / SOP / PDF / CSV upload] --> B[Text extraction]
  B --> C[Overlapping text chunks]
  C --> D[SQLite KnowledgeChunk store]
  E[User question] --> F[TF-IDF retrieval + cosine similarity]
  D --> F
  F --> G[Top relevant passages + source IDs]
  G --> H{LLM configured?}
  H -->|No| I[Offline cited extractive answer]
  H -->|Ollama| J[Local Ollama model]
  H -->|Opted-in Anthropic| K[Claude API]
  I --> L[Copilot response + source chips]
  J --> L
  K --> L
```

Upload procurement policies, supplier onboarding SOPs, quality procedures, or certificate requirements from **Knowledge base**. Ask the copilot questions such as “What documents are mandatory for an automotive supplier?” Answers show retrieved source chips. With no model configured, it remains fully offline and uses a transparent extractive fallback. RAG never authorises a supplier decision.

### LLM configuration

See `.env.example` and `DEPLOYMENT.md`. Default is `AI_LLM_PROVIDER=none`. For local inference, use Ollama. Anthropic use is optional and external context transmission is blocked unless `RAG_ALLOW_EXTERNAL_CONTEXT=true` is explicitly enabled. Do not send confidential supplier material to an external provider without organisational approval.

### Web deployment

Use the included `render.yaml` as a Render Blueprint or deploy with Docker. Follow `DEPLOYMENT.md`. A persistent disk is configured for SQLite; for production scale, use PostgreSQL, object storage, backups, monitoring, and managed secrets. A hosting account and user authorization are required to publish a live public URL.
