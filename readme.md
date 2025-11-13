--- README.md ---
# Book Clerb Poll
A full-stack voting/poll web app to create book polls, fetch book metadata from public book APIs, let friends vote (ranked 1-3), and compute a winning book using a points-based algorithm (Borda-like).

This repo includes:
- `backend/` — Flask + SQLite API (auth-lite) that proxies book API requests and stores polls/votes.
- `frontend/` — React (single-file preview) using Tailwind utility classes.

APIs supported (configurable): Google Books API (recommended), Open Library API. Goodreads public API is deprecated (no new keys). See notes in the chat.


--- backend/.env.example ---
FLASK_ENV=development
GOOGLE_BOOKS_API_KEY=    # optional - Google Books works without an API key for basic queries, but quotas apply
BOOK_API="google"        # or "openlibrary"


--- deployment-notes.md ---
1. Backend: run `python -m venv venv; pip install -r requirements.txt`, copy `.env.example` to `.env`, then `python app.py`.
2. Frontend: create a React app, copy App.jsx into src/, install Tailwind, set REACT_APP_BACKEND_URL to your backend.
3. Deploy backend to Render/Heroku or any container. Deploy frontend to Netlify/Vercel.

--- END ---

