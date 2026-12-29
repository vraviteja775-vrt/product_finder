# Product Recommendation Chatbot

## Files
- `app.py`: Flask server and API (`/api/chat`, `/api/products`, `/api/health`)
- `chatbot/data.py`: loads, validates and cleans the CSV
- `chatbot/search.py`: SBERT embeddings and FAISS index
- `chatbot/nlu.py`: reads budget, category, brand, specs and use from a message
- `chatbot/engine.py`: chat context, filtering and ranking
- `templates/`, `static/`: chat interface
- `tests/test_app.py`: API tests
- `data/`: your CSV

## Run (Windows PowerShell)
Open this folder in VS Code, then:

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

## Run (macOS / Linux)

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python app.py

Open http://127.0.0.1:5000. The first start downloads the SBERT model, so it needs internet.

## Test

    .\.venv\Scripts\python.exe -m unittest discover -s tests -t .     # Windows
    .venv/bin/python -m unittest discover -s tests -t .               # macOS / Linux

## Sample queries (in order)
1. `phone under 20000 with good battery`
2. `show cheaper`
3. `laptop for coding under 60000`
4. `compare`
5. `noise cancelling earbuds under 6000`
6. `headphones for travel, not Sony`
7. `tell me about iPhone 18 Pro`
8. `laptop under 5000` (no match)

## Notes
- Prices and specs come only from the CSV and are not live. Missing values are not shown.
- Photos use `images/P001.jpg` etc. if present, otherwise the CSV's `image_url`.
- Restart the app after editing the CSV. Chat context is lost on restart.

## Chat context
Naming a product type ("laptop ...") starts a new search. Messages without one ("under 50000", "only Dell", "show cheaper") refine the current search.
