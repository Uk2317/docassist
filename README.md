# DocAssist — Django, React and document question answering

DocAssist lets registered users upload a PDF or TXT file, ask questions, retrieve relevant source passages, and optionally generate answers using the OpenAI API. Each user's documents and question history are isolated by account. The backend uses Django and SQL; the frontend uses React and Vite.

## Features and limits
- PDF (text-based, not scanned) and UTF-8 TXT upload, up to 4 MB and 100 pages.
- TF-IDF and cosine similarity retrieve up to four passages. This is **lexical retrieval**, not an embedding-based semantic vector database.
- Optional RAG-style generation: the backend sends the question and retrieved passages to the configured model. Without `OPENAI_API_KEY`, it shows passages only; it does not generate answers.
- SQLite in local development; PostgreSQL in production. Public account registration, session authentication, CSRF protection, password validation, per-user document filtering and basic request limits are included.
- Source references are requested from the model but **not automatically verified**. Answers may be inaccurate or affected by malicious document instructions; review sources.
- The deployment files are prepared but an actual Render/Vercel deployment is not verified until you deploy and test it yourself. OpenAI integration was tested using a mock, not a real API key.

## Local setup
Prerequisites: Python 3.10+ and Node.js 18+.

1. In `backend`, create and activate a virtual environment, then run `pip install -r requirements.txt`.
2. Copy `backend/.env.example` to `backend/.env`. Set a long random `DJANGO_SECRET_KEY`. For generated answers, also set `OPENAI_API_KEY` and `OPENAI_MODEL`. Keep `.env` private.
3. Run `python manage.py migrate`, `python manage.py createcachetable`, then `python manage.py runserver 0.0.0.0:8000`.
4. In `frontend`, run `npm install`, then `npm run dev -- --port 5174`. Open the displayed URL. Vite proxies `/api` to Django.
5. Create an account, then upload a sample document. Configure the backend API key only on the server, never in the browser or source control.

Run automated backend tests using `python manage.py test documents`. The LLM test mocks the provider and does not incur charges.

See **DEPLOYMENT.md** for the Render + Vercel setup.

## Security and privacy
This is a portfolio application, not independently security-audited. Before handling real user or confidential data, arrange a security review, proper infrastructure protections, monitoring, tested backups and retention/deletion policies. Document text and questions are stored in the database. When AI is enabled, retrieved passages and questions go to OpenAI and are subject to its terms and charges. Uploaded files may contain malicious content; file validation, prompt injection protections and result verification are not exhaustive.

Anyone can register. Daily AI request caps default to 10 attempts per user and 100 globally, including provider failures; set `LLM_DAILY_USER_LIMIT` and `LLM_DAILY_GLOBAL_LIMIT` on the backend. These caps limit attempts, not money, so also configure provider spending controls and monitor usage. No CAPTCHA, email verification, account recovery, malware scanning, OCR, background jobs, semantic search or independently measured accuracy is included. Basic request throttling may need adaptation when multiple users share a proxy IP; a security review and additional abuse protections are needed before public rollout.

## Code layout

- `frontend/src/main.jsx`: application state, document library and chat UI.
- `frontend/src/Auth.jsx` and `frontend/src/api.js`: account form and same-origin API requests.
- `frontend/api/proxy.js`: Vercel server-side proxy; the model key stays on the Django server.
- `backend/documents/views.py`: authentication, upload and question endpoints.
- `backend/documents/retrieval.py`: text chunking and TF-IDF passage ranking.
- `backend/documents/models.py`: document, passage, history and daily usage tables.
- `backend/documents/tests.py`: API, authorization, usage-limit and retrieval tests.

For development, install `backend/requirements-dev.txt`; run `ruff check .` and `ruff format --check .` from `backend`. Run `npm run format:check` and `npm run build` from `frontend`. Python dependency versions are ranges rather than a fully pinned lock file; freeze and review dependencies before a production release.
