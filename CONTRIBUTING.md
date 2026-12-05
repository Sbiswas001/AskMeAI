# Contributing to AskMeAI

Thanks for helping improve AskMeAI! Here is how to get set up locally and open clean pull requests.

## Local Setup

1. Clone the repository and create a branch for your change:

```bash
git checkout -b feat/your-feature-name
```

2. Create a Python 3.14+ virtual environment and install dependencies:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
```

*(Alternatively, inside `app/` you can use `uv sync`.)*

3. Configure your environment and resume file:

- Copy `.env.example` to `.env` and add your `groq_api_key`.
- Place a `.pdf` or `.docx` resume in `data/` (or set `RESUME_PATH` in `.env`).
- Optional: place extra portfolio markdown/text notes inside `data/knowledge/`.

## Running the App

- **Web UI + API:**

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` for the web UI, or `http://127.0.0.1:8000/docs` for Swagger API docs.

- **Interactive CLI:**

```bash
python -m app.core.user_intent_check
```

## Quality Checks

Before opening a pull request, run linting and the full automated test suite (tests mock Groq calls so no API key is required):

```bash
ruff check app tests
ruff format --check app tests
pytest
```
