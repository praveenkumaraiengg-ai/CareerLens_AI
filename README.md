# CareerLens AI — Resume and Job Match Assistant

CareerLens is a small full-stack application I built to explore a practical use of retrieval-augmented generation (RAG). It lets someone upload a resume and a job description, ask questions about the documents, and get an initial comparison of the candidate's experience against the role.

The idea is straightforward: instead of asking an AI model to review a long document from memory, the application extracts the text, breaks it into smaller pieces, retrieves the pieces that relate to a question, and sends that context to the model. This makes the response more grounded in the uploaded material.

> **Project status:** This is a working prototype and learning project. It is not a production hiring or candidate-screening system. Review the limitations and production notes before using it with real personal data.

## What it can do

- Upload resumes and job descriptions in PDF, DOCX, or TXT format.
- Extract text and split it into overlapping chunks.
- Create embeddings and store the chunks in a persistent ChromaDB collection.
- Retrieve relevant content when a user asks a question.
- Generate a document-based answer with source filenames.
- Produce an AI-generated comparison covering strengths, gaps, and resume improvements.

## Technology choices

| Part | Technology | Why it is here |
|---|---|---|
| Frontend | React, TypeScript, Vite | A quick, typed interface for uploads and results |
| API | Python, FastAPI | Lightweight endpoints and straightforward request validation |
| LLM | OpenAI API | Generates answers using the retrieved document context |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) | Converts text chunks and questions into vectors |
| Vector store | ChromaDB | Stores vectors locally and supports similarity retrieval |
| File parsing | pypdf, python-docx | Reads common resume and job-description formats |

I kept the stack intentionally small. The goal was to demonstrate the full flow clearly rather than add infrastructure that a local prototype does not need.

## How the application works

1. The user uploads a resume or job description from the React interface.
2. FastAPI receives the file and checks its extension.
3. The backend extracts text using the relevant parser.
4. The text is cleaned and split into chunks of about 900 characters, with 150 characters of overlap.
5. Sentence Transformers creates embeddings for those chunks.
6. ChromaDB stores the chunks and their metadata.
7. When the user asks a question, the backend embeds the question and retrieves up to five relevant chunks.
8. The retrieved text is sent to the OpenAI model with instructions to stay within the supplied evidence.
9. The response is returned to the interface.

The match review follows the same general idea. It retrieves resume-related and job-related content and asks the model to compare the evidence. The score in that report is an approximate model-generated estimate; it is not a statistically validated score or a prediction of hiring success.

## Run it locally

### Requirements

- Python 3.11
- Node.js 20 or later
- An OpenAI API key

### 1. Configure the backend

From the project root:

```bash
cd backend
python -m venv .venv
```

Activate the environment:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install packages and create your environment file:

```bash
pip install -r requirements.txt
cp .env.example .env
```

On Windows, copy `.env.example` to `.env` manually if `cp` is unavailable. Open `.env` and add your API key:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Start the API from the `backend` directory:

```bash
uvicorn app.main:app --reload
```

The API should be available at `http://localhost:8000`. You can check `http://localhost:8000/api/health` to confirm it is running.

### 2. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local address printed by Vite, normally `http://localhost:5173`.

### 3. Try the application

Upload a resume and a job description. Once both are processed, run the match review or ask a question such as:

- Which requirements in this job description are already supported by my resume?
- What skills should I make more visible?
- Which job requirements do not have clear evidence in my resume?

Use sample or anonymised documents while testing.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Basic health check |
| GET | `/api/documents` | Lists documents uploaded in the current backend process |
| POST | `/api/upload?doc_type=resume` | Uploads a resume |
| POST | `/api/upload?doc_type=job` | Uploads a job description |
| POST | `/api/chat` | Answers a question using retrieved content |
| POST | `/api/analyze` | Creates a resume and job-description comparison |

FastAPI also provides interactive API documentation at `/docs` while the backend is running.

## RAG decisions and trade-offs

**Chunk size and overlap:** I used chunks of roughly 900 characters and an overlap of 150 characters. The overlap helps preserve context when a sentence or skill description sits near a chunk boundary. These values are starting points, not universal best settings. A more mature version should compare different chunking strategies using a small evaluation set.

**Top-five retrieval:** The application retrieves up to five chunks for a question. This keeps the prompt reasonably focused. It can miss useful information when a document is long or when a question needs evidence spread across several sections. Retrieval quality should be measured before increasing the number blindly.

**Local vector storage:** ChromaDB's persistent client keeps the vector collection on disk between runs. The current document list shown in the UI is held in application memory, however, so that list resets when the backend restarts. The vector records remain on disk. A production version should keep document metadata in a database and link it reliably to each user's account.

**Grounding instructions:** The model is instructed not to invent qualifications or experience and to say when the supplied context does not contain an answer. Prompt instructions help, but they do not guarantee factual accuracy. Users should verify important claims against the original documents.

## Engineering notes

- File types are checked before parsing.
- Empty files and documents with no extractable text are rejected.
- API errors are returned with useful HTTP status codes.
- The API key is read from an environment variable and should never be committed.
- Uploaded source files are not retained by this prototype; extracted chunks are stored in ChromaDB.
- The local CORS configuration allows the Vite development origin only.

## What I would improve before production

This prototype is a starting point. Before using it with real users or sensitive resumes, I would address the following:

1. Add authentication and strict user-level data isolation.
2. Store document records, ownership, upload status, and audit events in PostgreSQL.
3. Add deletion endpoints so users can remove their documents and associated vector records.
4. Add file-size limits, malware scanning, safer parsing, and OCR for scanned PDFs.
5. Add automated unit, API, and end-to-end tests.
6. Add retrieval evaluation with representative questions and expected source passages.
7. Consider hybrid search and a reranker if semantic retrieval alone is not accurate enough.
8. Add rate limits, request logging with sensitive data redaction, monitoring, and secret management.
9. Use a deterministic, explainable rubric for any numerical match score instead of presenting an LLM estimate as an objective measure.
10. Deploy the frontend and API separately, use managed storage and a managed database, and secure all traffic with HTTPS.

## Repository structure

```text
CareerLens_AI/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   └── services.py
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── style.css
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── docker-compose.yml
└── README.md
```

## Development approach

I approached this as an end-to-end prototype: first get document upload and text extraction working, then add chunking and vector retrieval, and finally connect the retrieved context to the language model. Keeping those steps separate makes it easier to troubleshoot whether an issue comes from parsing, retrieval, or generation.

AI coding tools can help with scaffolding and debugging, but the implementation still needs to be run, tested, and understood by the developer. Before presenting or submitting this project, run it locally, test it with a few different documents, and update this section to accurately describe the tools you actually used and the changes you personally made.

## Important limitations

- Scanned PDFs may not produce usable text because OCR is not included.
- The app has no login, user isolation, or document deletion workflow.
- The visible document list is in memory and resets when the backend restarts.
- Retrieval uses semantic similarity only; there is no keyword search or reranking.
- The analysis score is generated by the language model and should be treated as a rough indication only.
- The current project has not been independently security-reviewed or load-tested.

Do not upload confidential or personally sensitive documents to this demo unless you have permission and understand how your API provider processes data.
