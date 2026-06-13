# 📚 RAG Technical Documentation Assistant

A self-corrective Retrieval-Augmented Generation (RAG) system built with **LangGraph**, **FastAPI**, and **Groq**, featuring conversation memory, web search fallback, and a Streamlit chat UI.

---

## 🏗️ Architecture

```
User Question
      ↓
┌─────────────────────────────────────────────────────┐
│                  LangGraph Workflow                  │
│                                                     │
│  Node 1: Query Analysis                             │
│  • Classifies query type (how-to / conceptual /     │
│    troubleshooting / api-reference / general)       │
│  • Rewrites query for better retrieval              │
│  • Resolves follow-up questions using chat history  │
│         ↓                                           │
│  Node 2: Retrieval                                  │
│  • Searches ChromaDB vector store                   │
│  • Adaptive top-k (7 for how-to, 4 for conceptual) │
│         ↓                                           │
│  Node 3: Document Grading (Self-Corrective)         │
│  • LLM grades each chunk as relevant/irrelevant     │
│  • Retries with rewritten query (max 3 times)       │
│  • Falls back to Tavily web search if all fail      │
│         ↓                                           │
│  Node 4: Generation                                 │
│  • Generates answer strictly from graded chunks     │
│  • Includes source citations                        │
│  • Format adapts to query type                      │
│         ↓                                           │
│  Node 5: Hallucination Check                        │
│  • Verifies answer is grounded in source chunks     │
│  • Triggers regeneration if hallucination detected  │
└─────────────────────────────────────────────────────┘
      ↓
Final Answer + Sources
```

### Conditional Routing
- **Relevant docs found** → Generation
- **No relevant docs** → Rewrite query → Retry (up to 3×)
- **Max retries hit** → Tavily web search → Generation
- **Hallucination detected** → Regenerate

---

## 🚀 Features

- ✅ **Self-corrective RAG** — automatically retries with rewritten queries
- ✅ **Hallucination check** — verifies answers against source documents (Self-RAG inspired)
- ✅ **Web search fallback** — uses Tavily when local docs have no answer
- ✅ **Conversation memory** — session-based chat history for follow-up questions
- ✅ **Adaptive retrieval** — top-k varies by query type
- ✅ **Streamlit chat UI** — interactive frontend with source citations and feedback
- ✅ **FastAPI backend** — full REST API with Swagger docs

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Workflow orchestration | LangGraph |
| LLM | Groq (llama-3.1-8b-instant) |
| Embeddings | SentenceTransformers (all-MiniLM-L6-v2) |
| Vector store | ChromaDB |
| Web search | Tavily |
| API framework | FastAPI |
| Frontend | Streamlit |
| Language | Python 3.11+ |

---

## ⚙️ Setup Instructions

### 1. Clone the repository
```bash
git clone https://github.com/your-username/rag-doc-assistant.git
cd rag-doc-assistant
```

### 2. Create virtual environment
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Mac/Linux
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
pip install tavily-python streamlit
```

### 4. Set up environment variables

Create a `.env` file in the root directory:

```env
# LLM
GROQ_API_KEY=your_groq_api_key_here
LLM_MODEL=llama-3.1-8b-instant
LLM_TEMPERATURE=0.2

# Embeddings
EMBEDDING_MODEL=all-MiniLM-L6-v2
TRANSFORMERS_OFFLINE=1

# ChromaDB
CHROMA_PERSIST_DIR=./data/chroma_db
CHROMA_COLLECTION_NAME=rag_documents

# Chunking
CHUNK_SIZE=500
CHUNK_OVERLAP=50

# Retrieval
TOP_K_DEFAULT=5
TOP_K_HOWTO=7
TOP_K_CONCEPTUAL=4
TOP_K_TROUBLESHOOTING=6
MAX_RETRIES=3

# Web Search Fallback
TAVILY_API_KEY=your_tavily_api_key_here
```

Get your API keys:
- **Groq** (free): https://console.groq.com
- **Tavily** (free, 1000/month): https://app.tavily.com

### 5. Ingest documents
```bash
python ingest_docs.py
```

### 6. Run the application

**Terminal 1 — FastAPI server:**
```bash
python main.py
```

**Terminal 2 — Streamlit UI:**
```bash
streamlit run streamlit_app.py
```

- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- Chat UI: http://localhost:8501

---

## 📡 API Reference

### POST `/query`
Submit a question and get an answer with sources.

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I add authentication in FastAPI?", "session_id": "my-session"}'
```

**Response:**
```json
{
  "question": "How do I add authentication in FastAPI?",
  "answer": "To add authentication in FastAPI, you can use OAuth2...",
  "sources": ["fastapi_basics.md"],
  "query_type": "how-to",
  "retry_count": 0,
  "hallucination_checked": true,
  "web_search_used": false,
  "session_id": "my-session",
  "error": null
}
```

### POST `/ingest`
Ingest new documents via URLs or file upload.

```bash
curl -X POST http://localhost:8000/ingest \
  -F "urls=https://fastapi.tiangolo.com/tutorial/"
```

### GET `/documents`
List all indexed document chunks.

```bash
curl http://localhost:8000/documents
```

### POST `/feedback`
Submit thumbs up/down feedback on an answer.

```bash
curl -X POST http://localhost:8000/feedback \
  -H "Content-Type: application/json" \
  -d '{"question": "...", "answer": "...", "rating": "thumbs_up"}'
```

### GET `/memory/{session_id}`
Get conversation history for a session.

```bash
curl http://localhost:8000/memory/my-session
```

### DELETE `/memory/{session_id}`
Clear conversation history for a session.

```bash
curl -X DELETE http://localhost:8000/memory/my-session
```

---

## 📁 Project Structure

```
rag-doc-assistant/
├── main.py                          # FastAPI app entry point
├── streamlit_app.py                 # Streamlit chat UI
├── ingest_docs.py                   # Document ingestion script
├── requirements.txt
├── .env                             # Environment variables (not committed)
├── app/
│   ├── workflow.py                  # LangGraph workflow definition
│   ├── memory.py                    # In-memory conversation store
│   ├── config.py                    # Config loaded from .env
│   ├── models/
│   │   └── state.py                 # LangGraph state schema
│   ├── nodes/
│   │   ├── node_query_analysis.py   # Node 1: classify + rewrite query
│   │   ├── node_retrieval.py        # Node 2: ChromaDB similarity search
│   │   ├── node_document_grading.py # Node 3: LLM relevance grading
│   │   ├── node_generation.py       # Node 4: answer generation
│   │   ├── node_hallucination_check.py # Node 5: hallucination check
│   │   └── node_web_search.py       # Tavily web search fallback
│   └── utils/
│       ├── ingestion.py             # Document loading + chunking
│       └── vector_store.py          # ChromaDB wrapper
├── docs/                            # Sample document corpus
│   ├── fastapi_basics.md
│   ├── pydantic_guide.md
│   └── langchain_guide.md
└── data/
    └── chroma_db/                   # Persisted vector store
```

---

## 🧠 Design Decisions & Tradeoffs

### Chunking Strategy
Used a two-pass strategy:
1. **Markdown header splitting** — preserves section context (headings stay with their content)
2. **RecursiveCharacterTextSplitter** — splits oversized sections with 500 char chunks, 50 char overlap

This preserves semantic meaning better than naive character splitting, especially for technical docs.

### Embedding Model
Chose `all-MiniLM-L6-v2` (SentenceTransformers) over OpenAI embeddings because:
- Runs fully locally — no API cost or latency
- Fast inference on CPU
- Good quality for technical English text

### LLM: Groq llama-3.1-8b-instant
- Fast inference (560 tokens/sec)
- Free tier generous enough for development
- Small model keeps token usage low across multiple LLM calls per query

### Conversation Memory
Used in-memory session store (Python dict) rather than a database because:
- Zero setup complexity
- Perfect for single-user local demo
- Assignment scope doesn't require persistence across restarts

### Tradeoff: Multiple LLM Calls Per Query
Each query makes 3–4 LLM calls (analysis + grading + generation + hallucination check). This improves quality but burns tokens faster on free tiers. A production system would batch grading into one call.

---

## 🔧 What I Would Improve With More Time

1. **Batch document grading** — grade all chunks in one LLM call instead of per-chunk
2. **Persistent memory** — SQLite or Redis for cross-session conversation history
3. **PDF support** — add `pdfplumber` to the ingestion pipeline
4. **Better rewrite strategy** — LLM-based query rewriting instead of simple string prepending
5. **Streaming responses** — stream tokens to Streamlit for faster perceived response time
6. **Evaluation pipeline** — RAGAS metrics (faithfulness, relevance, context recall)

---

## 📄 Document Corpus

The sample corpus covers three Python libraries:
- `fastapi_basics.md` — FastAPI routing, middleware, auth, dependency injection
- `pydantic_guide.md` — Pydantic models, validation, serialization
- `langchain_guide.md` — LangChain chains, retrievers, memory, prompts

You can ingest your own documents via the `/ingest` API endpoint or the Streamlit sidebar.

---

## 👤 Author

Built as part of an AI/ML Engineer Intern assessment.
