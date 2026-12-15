# Build validation record

- `python -m compileall -q app tests seed.py run.py`: passed.
- `python -m app.ai.train`: passed; generated the GradientBoosting model, IsolationForest model and metadata.
- `python -m pytest -q tests/test_ai_risk.py`: 33 passed.
- Full `python -m pytest -q`, `python seed.py`, and `python run.py` were attempted but could not execute in this build environment because Flask, Flask-SQLAlchemy, Flask-Login and Flask-WTF are not preinstalled and outbound package-index DNS/network access is unavailable. `pip install -r requirements.txt` was attempted and failed at the package-index connection step. Install the listed requirements in a network-enabled Python 3.11+ environment before running the web app and workflow tests.

Model metrics from the fixed-seed 3,000-row synthetic dataset:
- Holdout accuracy: 0.855
- Holdout macro-F1: 0.8366
- 5-fold CV accuracy mean: 0.8570 (std 0.0175)
