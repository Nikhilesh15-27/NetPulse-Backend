# NetPulse API

A small modular FastAPI application with in-memory device storage.

Device and alert data are held in memory only. Restarting the application clears all registered devices and alerts.

Install dependencies and start the development server:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive docs are at `/docs`.

Run tests with `pytest`.