# ALM 25.1 SaaS — Data Fetch Framework

Recursive fetch of Requirements, Test Cases, and Defects from OpenText ALM 25.1 SaaS.

---

## Project Structure

```
alm-framework/
├── backend/
│   ├── core/
│   │   ├── config.py            # Config loader + validation
│   │   ├── session.py           # Auth session (2-step LWSSO + QCSession)
│   │   ├── paginator.py         # 1-based pagination, field flattening
│   │   ├── folder_traversal.py  # BFS recursive folder walker
│   │   └── exceptions.py        # Typed exception hierarchy
│   ├── modules/
│   │   ├── base.py              # Abstract base module
│   │   ├── test_cases.py        # Test cases + folder traversal
│   │   ├── requirements.py      # Requirements + folder traversal
│   │   └── defects.py           # Defects (flat, with query filter)
│   ├── utils/
│   │   └── logger.py
│   ├── main.py                  # FastAPI server
│   ├── requirements.txt
│   └── .env.example             # ← copy to .env and fill in
└── frontend/
    └── src/
        └── App.jsx              # React UI
```

---

## Backend Setup

```bash
cd backend
cp .env.example .env
# Edit .env — fill in ALM_BASE_URL, ALM_DOMAIN, ALM_PROJECT, credentials, folder names

pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

API is now at http://localhost:8000

Swagger docs: http://localhost:8000/docs

---

## Frontend Setup

```bash
# In a new terminal
npx create-react-app alm-ui
cd alm-ui
cp ../frontend/src/App.jsx src/App.jsx
npm start
```

UI is now at http://localhost:3000

---

## API Endpoints

| Method | Endpoint               | Description                                      |
|--------|------------------------|--------------------------------------------------|
| GET    | /api/health            | Config + connectivity check                      |
| POST   | /api/connect           | Validate credentials on demand                   |
| GET    | /api/test-cases        | Recursive fetch from test_root_folder            |
| GET    | /api/requirements      | Recursive fetch from req_root_folder             |
| GET    | /api/defects           | Flat fetch, optional ?query={status[Open]}       |
| GET    | /api/folders/tests     | Returns folder tree only                         |
| GET    | /api/fetch-all         | All three entities in one session                |

---

## Folder Traversal Logic

1. FolderTraverser locates the root folder by name (exact match)
2. BFS walks all child folders recursively to any depth
3. For each folder ID, tests/requirements are fetched with `parent-id` filter
4. Each entity is tagged with its `folder_id` and full `folder_path`

To start from a subfolder, pass `?folder=Sprint+1` to any endpoint.

---

## Error Handling

| Exception          | Cause                                  | HTTP |
|--------------------|----------------------------------------|------|
| ALMAuthError       | Bad credentials, expired session       | 401  |
| ALMConnectionError | Server unreachable, timeout            | 503  |
| ALMNotFoundError   | Entity or URL not found                | 404  |
| ALMFolderError     | Folder name not found in ALM           | 404  |
| ALMRateLimitError  | 429 from server                        | 429  |
| ALMRequestError    | Other 4xx/5xx from server              | 502  |

---

## Known Constraints

- **Folder names are case-sensitive** in ALM — match exactly what you see in ALM UI
- **ALM 25.1 SaaS session TTL is 1 hour** — long fetches on large projects auto-reauthenticate
- **Defects are not folder-structured** in classic ALM — use OQL query filter instead
- **Test set runs** are not included — this fetches Test Plan (design) entities only
- **Page size vs max pages** — if you have >5000 tests, increase ALM_MAX_PAGES in .env
