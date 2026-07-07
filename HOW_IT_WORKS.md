# How Sanya AI Works — A Complete Walkthrough

This document explains every part of the application in plain language, assuming you have never used Reflex, DeepSeek, Supabase, or Google Cloud before.

---

## The Big Picture

When a user opens the app in their browser and types "I want to draft a rental contract", here is the full chain of events:

```
Browser (Next.js UI)
  → Reflex backend (Python)
    → Supabase (load chat history)
    → DeepSeek API (Agent 1: ask follow-up questions)
    → Supabase (save new messages)
  → Browser (display reply)
```

Everything is Python. Reflex compiles your Python into a React frontend and a FastAPI backend automatically — you never write JavaScript or API routes.

---

## Tech Stack Explained From Scratch

### Reflex
Think of it like Streamlit, but instead of a slow reloading data-science app, it compiles into a real production-grade React app. You write Python classes and functions. Reflex handles:
- Building the HTML/CSS/JavaScript frontend
- Running a WebSocket connection between the browser and your Python backend
- Syncing state (variables) between frontend and backend automatically

### DeepSeek API
DeepSeek is an AI model company (similar to OpenAI). Their API is compatible with the OpenAI Python SDK — meaning you talk to it the exact same way you would talk to ChatGPT, just with a different `base_url` and `api_key`. You send a list of messages (the conversation history) and get a reply back.

### Supabase
Supabase is a hosted PostgreSQL database with extras bolted on. Think of it as a managed database + file storage that you interact with through a Python SDK instead of writing raw SQL most of the time. It has two parts used here:
- **PostgreSQL tables** — store chat messages and session state
- **Storage Buckets** — store files (like Dropbox folders accessible via code)

### Google Cloud Vision
A Google API that reads text out of images. You send it a JPEG or PNG as raw bytes, and it returns the text it found. Used only when the user uploads a scanned photo of a physical contract.

### PyMuPDF (`fitz`)
A Python library that reads PDF files. It opens the PDF in memory and extracts all the text from each page. Runs entirely on your server — no external API call needed.

---

## File-by-File Breakdown

### `config.py` — The Settings Hub

```python
class Settings(BaseSettings):
    deepseek_api_key: str
    supabase_url: str
    ...
```

`pydantic-settings` reads your `.env` file and maps each line into a typed Python variable. If a required key is missing, the app crashes immediately at startup with a clear error — better than a mysterious failure later.

Every other file imports `from config import settings` and uses `settings.deepseek_api_key` etc. This means you change credentials in one place only.

---

### `sanya/models.py` — The Data Shapes

```python
class ContractData(BaseModel):
    landlord_name: Optional[str] = None
    rent_amount: Optional[float] = None
    ...
    def is_complete(self) -> bool: ...
```

This is the "schema" — a strict definition of what information you need to collect before you can generate a contract. Every field starts as `None`. As Agent 1 extracts answers from the conversation, these fields get filled in. `is_complete()` returns `True` only when all required fields are filled. This method is what unlocks the "Generate Contract" button.

`Message` models a single chat turn: a `role` (either `"user"` or `"assistant"`) and the `content` (the text). This mirrors exactly what the DeepSeek API expects.

---

### `sanya/agents/paralegal.py` — Agent 1 (The Interviewer)

This is the AI that chats with the user.

**The system prompt** is the most important part. It tells the AI exactly what role to play and what it must do:
```
You are Sanya, a Thai paralegal AI...
You must collect: contract_type, landlord_name, tenant_name...
When you have all fields, end your message with a JSON block: {"status": "complete", "data": {...}}
```

**`chat()` function:**
1. Builds a `messages` list in the format DeepSeek expects: `[{role, content}, ...]`
2. Prepends the system prompt
3. Appends the full conversation history (so the AI remembers everything)
4. Appends the new user message
5. Sends it to DeepSeek and gets a reply

```python
response = await client.chat.completions.create(
    model=settings.deepseek_model,
    messages=messages,
    temperature=0.7,   # some creativity — it's a conversation
)
```

The `await` keyword means this is async — the server does not freeze while waiting for DeepSeek to respond. Other requests can be handled in the meantime.

**`_extract_contract_data()` function:**
When Agent 1 has collected everything, it embeds a JSON block in its reply. This function scans the reply text for that block, parses it, and returns a `ContractData` object. If no block is found, it returns `None` (interview still ongoing).

---

### `sanya/agents/drafter.py` — Agent 2 (The Document Writer)

This is called only once, after the interview is complete.

Key difference from Agent 1: `temperature=0.0`. This means the AI gives the most deterministic, predictable output possible — no creative surprises in a legal document.

**`draft()` function:**
1. Takes the raw template text (e.g. the condo rental Thai template) and the completed `ContractData`
2. Sends both to DeepSeek with instructions to fill in the placeholders using formal Thai legal language
3. Returns the final document as a plain string

---

### `sanya/services/database.py` — Supabase Chat Memory

Without this, every time the user refreshes the page, the AI forgets the entire conversation.

The Supabase client is created once at module load:
```python
_client = create_client(settings.supabase_url, settings.supabase_service_key)
```

**`get_history(session_id)`** — fetches all messages for this session, ordered by time. Called before every AI request to give the AI full context.

**`save_message(session_id, message)`** — inserts one new row into the `messages` table immediately after a user sends or the AI replies.

**`get_contract_data` / `save_contract_data`** — the `sessions` table stores the collected contract fields as a JSON blob (`jsonb` column). When Agent 1 completes the interview, the extracted data is saved here. If the user refreshes, the app loads this back and knows the interview is already done.

The `session_id` is a UUID generated fresh in `state.py` when the user first loads the page. It ties all messages and session data together.

---

### `sanya/services/storage.py` — Supabase File Storage

Supabase Storage Buckets work like S3 or Google Drive folders — you upload bytes to a path, download by path, and delete by path.

**`download_template(template_name)`** — fetches the base legal template (e.g. `templates/condo_rental.txt`) from the bucket and returns it as a string. Templates live in Supabase so you can update them without redeploying the app.

**`upload_user_file(session_id, filename, data)`** — when a user uploads a PDF, it is stored at `uploads/{session_id}/{filename}`. Using the session ID in the path prevents collisions between users.

**`delete_user_file(path)`** — called after the file has been processed and the text extracted. There is no reason to keep a user's uploaded document longer than needed.

---

### `sanya/services/file_processor.py` — Reading PDFs and Images

**`extract_from_pdf(data)`** — uses PyMuPDF (`fitz`) to open the PDF from raw bytes (not a file path) and extract text page by page. Fast and runs locally with no API call.

**`extract_from_image(data)`** — sends the raw image bytes to Google Cloud Vision's `document_text_detection` endpoint. This is the OCR (optical character recognition) path for scanned physical documents.

**`extract_text(data, filename)`** — the public function that `state.py` calls. It looks at the filename extension and automatically routes to the right extractor. The caller does not need to know which one runs.

---

### `sanya/state.py` — The Brain of the App

This is the most important file. In Reflex, `State` is a Python class that holds all the data the frontend needs to display, and all the logic that runs when the user does something.

**State variables** (these automatically sync to the browser):
```python
session_id: str         # unique ID for this user's session
messages: list[dict]    # the chat history shown on screen
is_loading: bool        # shows a spinner when True
is_complete: bool       # shows the Generate button when True
document_text: str      # the final generated contract
```

**`on_load()`** — runs when the page first loads. Creates a new `session_id` if this is a fresh visit, then loads all previous messages and contract data from Supabase. This is how the app "remembers" users across page refreshes.

**`send_message(form_data)`** — the most complex handler:
1. Adds the user's message to `self.messages` immediately (optimistic update — the user sees their message appear instantly)
2. Sets `is_loading = True` (spinner appears)
3. Saves the message to Supabase
4. Fetches the full history from Supabase
5. Calls `paralegal.chat()` — waits for DeepSeek
6. Saves the AI's reply to Supabase
7. Strips the JSON block from the reply before displaying it (users should not see raw JSON)
8. If `ContractData` was returned, saves it to Supabase and sets `is_complete = True`

The `@rx.event(background=True)` decorator is critical. Without it, Reflex would block the entire server while waiting for DeepSeek. With it, the function runs in a background thread and uses `async with self:` to safely update state in batches.

**`generate_document()`** — triggered by the "Generate Contract" button:
1. Loads `ContractData` from `self.contract_data`
2. Downloads the right template from Supabase Storage
3. Calls `drafter.draft()` — waits for DeepSeek (temperature=0)
4. Stores the result in `self.document_text` — Reflex automatically shows it in the UI

**`handle_upload(files)`** — triggered when the user selects a file:
1. Reads the file bytes
2. Uploads to Supabase Storage (temporary storage)
3. Calls `file_processor.extract_text()` to get the text
4. Sends the text to Agent 1 as a special message asking for a risk summary
5. Deletes the file from Supabase (cleanup)

---

### `sanya/components/chat.py` — The Chat UI

Reflex components are Python functions that return UI elements. They look like React but written in Python.

**`message_bubble(msg)`** — renders a single chat message. Uses `rx.cond()` (Reflex's if/else for the UI) to style user messages blue on the right and assistant messages grey on the left.

**`chat_window()`** — uses `rx.foreach()` to loop over `State.messages` and render a bubble for each one. `rx.foreach` is required (instead of a Python `for` loop) because the list is reactive state — Reflex needs to track it.

**`chat_input()`** — a `rx.form` with a text input and submit button. `on_submit=State.send_message` wires the form directly to the state event handler.

---

### `sanya/components/upload.py` — The Upload UI

`rx.upload()` is a Reflex built-in component that handles file selection and drag-and-drop. The `id="contract-upload"` links it to the button below via `rx.upload_files(upload_id="contract-upload")`. When the user clicks "Analyze Document", Reflex reads the selected file and passes it to `State.handle_upload`.

---

### `sanya/sanya.py` — The Page Layout

This assembles the full page from components. Key structure:
```
vstack (vertical stack)
├── Header bar
├── chat_window()        ← scrollable, flex: 1 (takes remaining space)
├── upload_zone()
├── rx.cond(is_complete) ← only shown when interview is done
│   ├── Success callout
│   ├── Generate button
│   └── rx.cond(document_text) ← only shown after generation
│       ├── Text area preview
│       └── Download button
└── chat_input()         ← always visible at bottom
```

`app.add_page(index, route="/")` registers this page at the root URL.

---

### `rxconfig.py` — Reflex Configuration

Minimal config. Just tells Reflex the app is named `"sanya"` so it knows which Python package to look for.

---

### `Dockerfile` — Cloud Run Packaging

```dockerfile
FROM python:3.12-slim
RUN apt-get install libmupdf-dev   # system library PyMuPDF needs
COPY requirements.txt . && pip install ...
RUN reflex init                    # generates the Next.js frontend build
CMD ["reflex", "run", "--env", "prod", "--backend-port", "8080"]
```

Cloud Run expects the app to listen on port 8080. It starts the container when a request arrives and shuts it down when idle — you pay nothing for idle time.

---

## The Full Request Lifecycle (Step by Step)

```
1. User types "I want to rent out my condo" and hits Enter
2. Browser sends the form data over WebSocket to the Reflex backend
3. State.send_message() starts running in a background task
4. "is_loading = True" → browser shows spinner immediately
5. User message saved to Supabase messages table
6. Full history loaded from Supabase (just the one message so far)
7. History + new message sent to DeepSeek API
8. DeepSeek returns: "Great! What is the tenant's name?"
9. AI reply saved to Supabase messages table
10. State updates: messages list gets the new bubble, is_loading = False
11. Browser re-renders: spinner gone, AI reply appears

... (several more turns) ...

12. Agent 1 has all fields → reply contains ```json {"status": "complete", ...}```
13. JSON block extracted → ContractData object created
14. ContractData saved to Supabase sessions table
15. is_complete = True → "Generate Contract" button appears

16. User clicks "Generate Contract"
17. State.generate_document() runs
18. ContractData loaded from self.contract_data
19. Template downloaded from Supabase Storage bucket
20. Template + data sent to DeepSeek (temperature=0)
21. Final contract text returned
22. document_text = contract → text area and download button appear

23. User clicks "Download .txt"
24. Browser downloads the file directly from the state variable
```

---

## Common Questions

**Why store messages in Supabase instead of just keeping them in State?**
Reflex State lives in server memory. If the server restarts (Cloud Run scales to zero after inactivity), all in-memory state is lost. Supabase persists across restarts.

**Why does Agent 1 embed JSON in its reply?**
DeepSeek cannot call functions or return structured data directly in the basic API. Asking it to include a JSON block at the end of its message when done is a simple, reliable alternative. The backend parses it out and hides it from the user.

**Why temperature=0 for Agent 2?**
Legal documents must be precise and consistent. A higher temperature introduces randomness — the same data might produce slightly different contracts each time. Temperature=0 gives the most deterministic output.

**Why delete uploaded files after processing?**
Privacy and cost. Users may upload sensitive contracts. There is no reason to store them after the text has been extracted.

**Why PyMuPDF for PDFs and Cloud Vision for images?**
PyMuPDF reads the actual text stored inside a digital PDF — fast, free, offline. Cloud Vision is needed for scanned images because there is no stored text — the image must be analyzed pixel by pixel. Using Cloud Vision on regular PDFs would be slower and cost money unnecessarily.
