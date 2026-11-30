# Device API

A small FastAPI modular monolith with an in-memory device repository. Data is reset when the application restarts.

Install dependencies with `pip install -r requirements.txt`, then start the app from the project root:

```bash
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive docs are at `/docs`.