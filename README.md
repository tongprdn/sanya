# Sanya AI — Thai Legal Document Assistant

AI-powered paralegal that conducts an interview, analyzes uploaded contracts, and generates formal Thai legal documents.

## Tech Stack

| Layer | Tool |
|---|---|
| Framework | Reflex (Python → Next.js + FastAPI) |
| AI Engine | DeepSeek API via `openai` SDK |
| Database | Supabase PostgreSQL |
| File Storage | Supabase Storage Buckets |
| PDF Processing | PyMuPDF |
| Image OCR | Google Cloud Vision |
| Hosting | Google Cloud Run (Docker) |

## Project Structure

```
sanya/
├── sanya/
│   ├── sanya.py          # Pages and routing
│   ├── state.py          # App state and event handlers
│   ├── models.py         # Pydantic schemas (Message, ContractData)
│   ├── agents/
│   │   ├── paralegal.py  # Agent 1: intake interview
│   │   └── drafter.py    # Agent 2: document generation
│   ├── services/
│   │   ├── database.py   # Supabase chat history
│   │   ├── storage.py    # Supabase file storage
│   │   └── file_processor.py  # PDF/image text extraction
│   └── components/
│       ├── chat.py       # Chat UI
│       └── upload.py     # File upload UI
├── templates/            # Base legal templates (also in Supabase)
├── config.py             # Settings from env vars
├── rxconfig.py           # Reflex config
├── Dockerfile
└── .env.example
```

## Getting Started

```bash
cp .env.example .env        # fill in your keys
uv sync
uv run reflex init
uv run reflex run
```

## Supabase Setup

Create two tables:

```sql
create table messages (
  id uuid primary key default gen_random_uuid(),
  session_id text not null,
  role text not null,
  content text not null,
  created_at timestamptz default now()
);

create table sessions (
  session_id text primary key,
  contract_data jsonb,
  updated_at timestamptz default now()
);
```

Create a storage bucket named `sanya-templates` and upload your template files to `templates/`.

## Deploy to Cloud Run

```bash
docker build -t sanya .
docker tag sanya gcr.io/YOUR_PROJECT/sanya
docker push gcr.io/YOUR_PROJECT/sanya
gcloud run deploy sanya --image gcr.io/YOUR_PROJECT/sanya --platform managed
```

## What's Next

- [ ] Add Thai language UI strings
- [ ] Support more contract types (employment, service agreements)
- [ ] Add user authentication (Supabase Auth)
- [ ] Stream AI responses for faster perceived response time
- [ ] Export contracts as PDF (using `reportlab` or `weasyprint`)
