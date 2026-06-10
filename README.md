# Baby Nutrition Planner

Starter FastAPI project for an AI-powered baby nutrition planner.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

## Run Streamlit UI

```bash
streamlit run streamlit_app.py
```

To enable AI personalization, set an OpenAI API key before launching:

```bash
export OPENAI_API_KEY="your-api-key"
streamlit run streamlit_app.py
```

You can override the default model with `OPENAI_MODEL`.

## Test

```bash
pytest
```

## API

- `GET /health`
- `POST /plans`
