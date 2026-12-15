# Windows PowerShell setup

## Important: open the project root

The project root is the directory that contains `requirements.txt`, `run.py`, `seed.py`, and the `app` folder. Before installing anything, verify it:

```powershell
Get-ChildItem
```

You should see `requirements.txt`, `run.py`, `seed.py`, and `app`. If you see another folder named `supplier_risk_system` instead, enter it first:

```powershell
Set-Location .\supplier_risk_system
```

## Install and run

Use Python 3.11 or newer:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m app.ai.train
python seed.py
python run.py
```

Then open <http://127.0.0.1:5000> in your browser.

If PowerShell blocks virtual-environment activation, run this once in the current PowerShell window and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Do not run `python -m app.ai.train`, `python seed.py`, or `python run.py` from the `Downloads` parent directory. Run them from the project root described above.


## New interactive AI features
After login, open **Knowledge base** in the sidebar to index procurement policies and supplier evidence (PDF/TXT/MD/CSV). Open **SupplierIQ Copilot** at the bottom-right to ask questions. The default mode is fully offline TF-IDF retrieval with a cited fallback answer. For a local LLM, install Ollama and pull a model, then set `AI_LLM_PROVIDER=ollama` and the model name in `.env`. To use optional Anthropic, run `pip install -r requirements-llm.txt` and explicitly enable external context only after reviewing data privacy. See `DEPLOYMENT.md` for web hosting.
