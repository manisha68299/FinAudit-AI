# FinAudit AI: Financial Statement Anomaly Detector
 
Upload a company's financial figures for two periods. The app shows what changed unusually,
explains it in plain English and writes a first draft of an audit memo.
 
*"Smart Audit. Safer Decisions."*
 
**Live demo:** https://finaudit-ai-2yt7.onrender.com/
 
---
 
## 1. The problem
 
An auditor has to compare this period's figures with the last period's, line by line.
 
- It takes a long time in spreadsheets.
- A big change can easily be missed.
- Companies name the same thing differently: "Turnover", "Sales", "Revenue".
- Each person writes the memo in a different way.
- Later it is hard to show **why** something was questioned.
 
**In one sentence:** how can we quickly and reliably find the figures that deserve a closer look?
 
## 2. The solution
 
| Job | Who does it | Why |
|---|---|---|
| Read the CSV | Python | Numbers are taken exactly from your file |
| Match different item names | Gemini (AI) | Names vary between companies |
| Confirm the names and amounts | **You** | AI can be wrong |
| Calculate changes and risk | Python | Same input always gives the same answer |
| Explain and draft the memo | Gemini (AI) | It writes clear sentences |
 
**The main idea: the AI helps with words, but it never decides what is flagged.**
A flag means "please check this". It does not mean fraud or a mistake.
 
## 3. Why build this (motivation)
 
- To remove the repetitive first round of audit work.
- To practise a complete application: screen, API, database, AI and Docker.
- To show how to use AI responsibly, with maths you can verify and a person checking.
 
## 4. Technology used
 
| Technology | Used for |
|---|---|
| Python 3.12 | The whole project |
| Streamlit | The screens you click |
| FastAPI + Uvicorn | The backend API and the server that runs it |
| PostgreSQL 16 | Storing statements, results and memos |
| SQLAlchemy (async) + asyncpg | Talking to the database from Python |
| Alembic | Creating the database tables |
| Google Gemini (`gemini-3.5-flash-lite`) | Item names, explanations, memo |
| Server-Sent Events (SSE) | Showing AI text while it is being written |
| Pandas | Reading CSV files |
| Plotly | Charts |
| fpdf2 | PDF download |
| Docker + Docker Compose | Running everything with one command |
| pytest | Automated tests |
| python-dotenv | Reading settings from `.env` |
| pypdf, python-multipart | PDF reading and file uploads (first version of the API) |
 
## 5. Architecture
 
### The parts and what each one is responsible for
 
```mermaid
flowchart TB
    U([User in a browser])
    subgraph Screen
        S[Streamlit<br/>streamlit_app.py]
    end
    subgraph Backend[FastAPI backend]
        R[routers/company.py<br/>receives requests]
        A[services/anomaly_service.py<br/>risk rules]
        G[services/gemini_service.py<br/>AI calls and streaming]
    end
    DB[(PostgreSQL)]
    AI[Google Gemini]
    U --> S
    S -->|HTTP| R
    R --> A
    R --> G
    R <--> DB
    G <--> AI
```
 
| Layer | Job | What it does not do |
|---|---|---|
| Screen | Reads the CSV, shows tables and charts, makes the PDF | It does not decide what is flagged |
| Backend | Checks input, calculates, saves, talks to Gemini | It does not draw anything |
| Database | Keeps statements, comparisons and memos | It does not calculate risk |
| Gemini | Suggests names, writes explanations and memos | It does not change amounts or flags |
 
### On my computer (Docker Compose)
 
```mermaid
flowchart LR
    B([Browser]) -->|8501| UI[ui container<br/>Streamlit]
    UI -->|8000| API[app container<br/>FastAPI]
    API -->|5432| D[(db container<br/>PostgreSQL)]
```
 
### Live on Render
 
```mermaid
flowchart LR
    B([Browser]) -->|HTTPS| S
    subgraph W[One Render web service]
        S[Streamlit<br/>public, port 10000] -->|localhost 8000| F[FastAPI<br/>private]
    end
    F --> D[(Render PostgreSQL)]
    F --> G[Google Gemini]
```
 
Only the screen is reachable from the internet. The API stays inside the service.
 
## 6. Workflow
 
### The user's journey
 
```mermaid
flowchart TD
    A[Upload or paste CSV] --> B[Choose name column, amount column, period]
    B --> C[Load: Gemini suggests standard names]
    C --> D{Names correct?}
    D -->|No| E[Edit them]
    E --> F[Confirm and save]
    D -->|Yes| F
    F --> G{Two periods saved?}
    G -->|No| A
    G -->|Yes| H[Compare]
    H --> I[Review flagged items]
    I --> J[AI explanation]
    I --> K[Audit memo and PDF]
```
 
### What happens behind the screen
 
```mermaid
sequenceDiagram
    participant U as User
    participant S as Streamlit
    participant F as FastAPI
    participant D as PostgreSQL
    participant G as Gemini
    U->>S: Upload CSV and click Load
    S->>F: Item names only
    F->>G: Suggest standard names
    G-->>S: Names (through FastAPI)
    U->>S: Confirm and save
    S->>F: Company, period, rows
    F->>D: Save statement
    U->>S: Compare
    S->>F: Two periods and threshold
    F->>D: Read both, save the review
    F-->>S: Changes and risk levels
    U->>S: Generate memo
    S->>F: Review id
    F->>G: Flagged figures and unmatched items
    G-->>S: Text, piece by piece (SSE)
    F->>D: Save the finished memo
```
 
## 7. Formulas and rules
 
### Change
 
```
difference = current - previous
change %   = (current - previous) / |previous| × 100
```
 
`|previous|` means the value without its minus sign, so the direction stays correct when
the old figure is negative.
 
Example: Marketing goes from 300,000 to 520,000.
`(520000 - 300000) / 300000 × 100 = +73.3%`
 
### Flag and risk
 
An item is flagged when the size of its change is **more than** the threshold (15% by default).
Rises and falls are treated the same way.
 
| Size of change | Result |
|---|---|
| 15% or less | Not flagged (shown as "Normal") |
| Above 15%, up to 20% | Low |
| Above 20%, up to 30% | Medium |
| Above 30% | High |
 
- You can set the threshold from 1 to 100 on the Comparison page.
- The 20% and 30% limits are fixed in `app/services/anomaly_service.py`.
  So with a threshold of 30 or more, every flag is High.
- Previous value 0: no percentage is possible, so it shows `n/a` and is not flagged.
- An item found in only one period is listed separately as unmatched.
- Items are matched by standard name, ignoring capital letters.
- The percentage is rounded to one decimal for display. The risk uses the unrounded value.
 
### Other numbers in the code
 
| Number | Meaning |
|---|---|
| 0.15 | Default threshold |
| 0.20 and 0.30 | Medium and High limits |
| 10 MB | Largest upload |
| More than 50% | Share of values that must be numbers for a column to count as an amount column |
| 4 | Largest items in the dashboard trend chart |
| 120 seconds | Longest wait used by the screen for a request |
| 100 / 30 characters | Longest company name / period |
 
### Number formats understood
 
`1,23,000`, `₹500`, `Rs. 500`, `$500`, and `(200)` which means -200.
Rows with no name or no number are skipped, and the screen tells you how many.
The app does not convert units or currencies, so use the same ones in both periods.
 
### A larger worked example
 
A test set of 30 made-up items, compared between 2024 and 2025 at 15%, gives
**15 flags: 12 High, 1 Medium and 2 Low.**
 
| Item | 2024 | 2025 | Change | Result |
|---|---|---|---|---|
| Legal Fees | 60,000 | 145,000 | +141.7% | High |
| Marketing | 300,000 | 520,000 | +73.3% | High |
| Export Sales | 900,000 | 620,000 | -31.1% | High |
| Long Term Loans | 2,000,000 | 2,450,000 | +22.5% | Medium |
| Product Sales | 4,800,000 | 5,650,000 | +17.7% | Low |
| Salaries | 1,200,000 | 1,310,000 | +9.2% | Normal |
 
## 8. What each screen does
 
| Screen | What you can do |
|---|---|
| Dashboard | See counts, charts, recent statements and activity |
| Upload Statements | Upload or paste CSV, check names, save |
| Comparison | Pick company, two periods and threshold; see table and charts |
| Anomaly Detection | Search and filter flagged items |
| AI Explanation | Get a plain-English explanation for one item |
| Audit Reports | Generate the memo and download it as PDF |
 
The sidebar also has a dark mode switch.
 
## 9. Database
 
| Table | What it keeps |
|---|---|
| `company_statements` | id, company, period, rows (JSON: original name, standard name, value) |
| `reviews` | id, company, result (JSON), memo, created_at |
 
```mermaid
erDiagram
    COMPANY_STATEMENTS {
        int id PK
        string company
        string period
        json rows
    }
    REVIEWS {
        int id PK
        string company
        json result
        text memo
        datetime created_at
    }
```
 
One company can have only one statement per period. Saving it again replaces it.
A review keeps its own copy of the compared figures.
 
The tables `statements`, `anomalies` and `audit_memos` belong to the first version of the API.
The new screens do not use them.
 
## 10. API
 
Interactive page: http://localhost:8000/docs
 
| Method | Address | Purpose |
|---|---|---|
| GET | `/health` | Is the backend running? |
| POST | `/company/normalize` | Suggest standard item names |
| POST | `/company/statements` | Save a statement |
| GET | `/company/statements` | List statements |
| POST | `/company/compare` | Calculate changes and save a review |
| POST | `/company/reviews/{id}/explain` | Stream an explanation |
| POST | `/company/reviews/{id}/memo` | Stream and save the memo |
 
The first version is still there: `POST /upload`, `/analyze/{period}`, `/memo/{period}`,
and a simple page at `/`. It takes its threshold from `THRESHOLD` in `.env`.
 
## 11. Folder guide
 
```
fin-intel/
├── streamlit_app.py          the screens
├── app/
│   ├── main.py               starts the backend
│   ├── config.py             settings
│   ├── database.py           database connection
│   ├── models.py, schemas.py tables and data shapes (first version)
│   ├── dependencies.py       gives each request a database session
│   ├── routers/company.py    the company flow
│   ├── routers/              upload, analyze, memo (first version)
│   ├── services/             risk rules, Gemini, file reading
│   ├── utils/period.py       finds the previous quarter or year
│   └── middleware/           logs each request
├── alembic/versions/         creates the tables
├── tests/                    automated tests
├── samples/                  test CSV files
├── static/index.html         simple first screen
├── .streamlit/config.toml    theme and upload limit
├── Dockerfile, docker-compose.yml
├── requirements.txt
└── .env.example              settings template
```
 
## 12. Run it, step by step
 
**You need:** Docker Desktop, VS Code and a Gemini API key from
https://aistudio.google.com/apikey
 
1. Open the `fin-intel` folder in VS Code and open a terminal.
2. Create your settings file (only if you do not have one):
   ```powershell
   copy .env.example .env
   ```
   On Mac or Linux use `cp`.
3. Open `.env` and set `GEMINI_API_KEY` and `POSTGRES_PASSWORD` (letters and numbers).
4. Check that `docker-compose.yml` has a `ui` service under `services`, in line with `app`:
   ```yaml
     ui:
       build: .
       command: streamlit run streamlit_app.py --server.address 0.0.0.0 --server.headless true
       environment:
         API: http://app:8000
       ports: ["127.0.0.1:8501:8501"]
       depends_on:
         - app
   ```
5. Start Docker Desktop, then run:
   ```powershell
   docker compose up --build
   ```
6. Open http://localhost:8501
7. To stop: press Ctrl + C, then `docker compose down`.
 
### Try it
 
Upload a CSV such as:
 
```csv
Particulars,2024,2025
Sales,800000,600000
Rent,100000,130000
Salaries,200000,210000
```
 
Save it once with `2024` as the amount column, and again with `2025`, under the same company
name. Compare the two. Expected: Sales -25% (Medium), Rent +30% (Medium), Salaries +5% (Normal).
 
### Tests
 
```powershell
pip install -r requirements.txt
python -m pytest
```
 
The four tests check the basics of the first version. They do not test the new company flow
or the screens.
 
## 13. Common problems
 
| Message | Fix |
|---|---|
| Cannot connect to the Docker API | Start Docker Desktop and wait |
| `.env` not found | Do step 2 |
| Password authentication failed | The database keeps its first password. Use that one, or run `docker compose down -v` (**deletes all data**) |
| Port already in use | Stop the other program using it |
| `streamlit` not found | Add it to `requirements.txt` and rebuild |
| Screen looks old | Rebuild, then press Ctrl + F5 |
 
## 14. Limits
 
- No login. Everyone using one copy of the app sees the same data.
- Dark mode changes for everyone using the same server.
- A result is lost from the screen on refresh, although it stays in the database.
- The new screens accept CSV only, not Excel or PDF.
- AI text can be wrong. A qualified person must check it.
- Item names and flagged figures are sent to Google's Gemini service. Use sample data unless
  you have permission.
 
## 15. Ideas for later
 
Login with separate data per user, a history of past reports, Excel and PDF uploads,
tests for the company flow, and risk limits you can change on screen.
 
## 16. Deployment on Render
 
**Live demo:** https://finaudit-ai-2yt7.onrender.com/
 
1. Push the code to GitHub. `.env` must never be included.
2. On Render, create a PostgreSQL database.
3. Create a web service from the repository, using Docker, in the same region.
4. Add the settings:
 
| Name | Value |
|---|---|
| `DATABASE_URL` | Render's Internal Database URL |
| `GEMINI_API_KEY` | Your key |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| `THRESHOLD` | `0.15` (used by the first version of the API) |
| `DEMO_PASSWORD` | Optional password for the screen |
 
5. Start both parts with the Docker Command `sh start.sh`, which creates the tables,
   starts FastAPI and then starts Streamlit.
6. Every push to GitHub can then be deployed to the same link.
 
`app/config.py` changes a `postgres://` or `postgresql://` address to
`postgresql+asyncpg://`, so Render's URL can be pasted as it is.
 
**Free plan limits:** the service sleeps when unused, so the first visit is slow, and the
free database expires after 30 days.
 
## 17. Problems I met and how they were solved
 
| Problem | Cause | Fix |
|---|---|---|
| Database password failed | The database kept its first password | Made the stored and sent passwords match |
| GitHub rejected a push | An API key was in `.env.example` | Removed it from the commit and used placeholders |
| Render could not start the app | The quoted start command was read as one name | Moved the commands into `start.sh` |
 
## 18. What this project shows
 
- Splitting work between fixed rules and AI, with a person checking.
- A screen, an API and a database working together.
- Running the same project locally with Docker and online on Render.
 
 