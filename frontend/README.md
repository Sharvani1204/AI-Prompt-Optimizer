# PromptOpt UI (`promptopt_ui`)

Light-theme Streamlit multipage frontend for the PromptOpt FastAPI backend.

## Setup
```powershell
pip install streamlit requests plotly pandas
```

## Run
Start the FastAPI backend on `http://localhost:8000` (from the repo root), then launch the UI:
```powershell
cd promptopt_ui
streamlit run App.py
```

## Environment Variables
- `PROMPTOPT_API_URL` (default: `http://localhost:8000`)
- `USE_MOCKS` (default: `false`) — Set to `true` to run with realistic sample data without the backend.

```powershell
$env:USE_MOCKS="true"
streamlit run App.py
```
