# My NotebookLM

A personal RAG (Retrieval-Augmented Generation) engine inspired by Google's NotebookLM. Upload a document and instantly get an AI-generated summary, a visual infographic, and a chat interface to ask follow-up questions.

## Features

- **Document Upload** — Supports PDF, PPTX, and DOCX files (up to 50MB)
- **Auto Summary** — Generates a concise summary (≤300 words) immediately after upload
- **Infographic Generation** — One-click visual breakdown with key themes, facts, and takeaway
- **Q&A Chat** — Ask follow-up questions about the document; answers are grounded in its content
- **Dark / Light Theme** — Toggle between themes, preference saved across sessions
- **Page Refresh Recovery** — Document and summary persist across browser refreshes

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python) |
| AI | Anthropic Claude API (`claude-sonnet-4-20250514`) |
| Vector Store | ChromaDB |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) |
| Document Parsing | `pypdf`, `python-pptx`, `python-docx` |
| Frontend | Vanilla HTML / CSS / JavaScript |
| Package Manager | `uv` |

## Setup

**1. Clone the repo**
```bash
git clone https://github.com/arshekhar9/My_NotebookLM.git
cd My_NotebookLM
```

**2. Add your API key**

Create a `.env` file in the project root:
```
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

Get your key at [console.anthropic.com](https://console.anthropic.com).

**3. Install dependencies**
```bash
uv sync
```

**4. Run the server**
```bash
cd backend
uv run uvicorn app:app --reload --port 8001
```

**5. Open the app**

Visit [http://localhost:8001](http://localhost:8001)

## How It Works

1. **Upload** a PDF, PPTX, or DOCX file
2. The document is parsed, chunked, and stored as embeddings in ChromaDB
3. Claude generates a **summary** (≤300 words) automatically
4. Click **Generate Infographic** to see a structured visual breakdown
5. Use the **chat** to ask any questions — Claude searches the document and answers based on its content

## Project Structure

```
My_NotebookLM/
├── backend/
│   ├── app.py                 # FastAPI endpoints
│   ├── config.py              # Centralized settings
│   ├── document_processor.py  # PDF/PPTX/DOCX parsing + chunking
│   ├── vector_store.py        # ChromaDB interface
│   ├── rag_engine.py          # Orchestrator
│   ├── ai_generator.py        # Claude API integration
│   ├── search_tools.py        # Tool-calling for Q&A
│   └── session_manager.py     # Conversation history
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
└── pyproject.toml
```
