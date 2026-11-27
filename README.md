# Device Service

A small FastAPI modular monolith with route, service, repository, and event
responsibilities. Device data is held in memory and is reset whenever the
application restarts.

Install dependencies and start the API:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The interactive API documentation is available at `http://127.0.0.1:8000/docs`.
Run the tests with `pytest`.

The default `DEVICE_REPOSITORY=memory` keeps the API isolated from a database.
To use MySQL, configure the MySQL variables and `DATABASE_URL` in `.env`, set
`DEVICE_REPOSITORY=mysql`, and apply migrations with `alembic upgrade head`.
The MySQL repository obtains a request-scoped SQLAlchemy session through the
FastAPI database dependency.
