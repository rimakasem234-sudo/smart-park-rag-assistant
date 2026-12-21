# Smart Park RAG AI Assistant

A Retrieval-Augmented Generation (RAG) conversational backend built to answer visitor questions about the **I Giganti della Sila** nature reserve (trails, visiting hours, tickets, directions, and historical context).

This repository focuses exclusively on the **AI assistant pipeline** and backend deployment—from web scraping and vector indexing to the FastAPI inference server and cloud deployment.

---

## System Architecture

![Smart Park RAG AI Assistant Architecture](images/smart-park-rag-architecture.png.jpeg)

---

## Technical Pipeline (`chatbot/`)

1. **Web Scraping & Translation (`scrap.py`)**
   - Collects structured content (`h1`, `h2`, `h3`, `p`, `li`, `article`) from 5 public sources (official FAI pages, Calabria Straordinaria, Komoot, and Italian Wikipedia) using `BeautifulSoup`.
   - Strips navigation and boilerplate elements, detects Italian text for translation into English via `deep-translator`, and removes duplicate entries per page.

2. **Knowledge Base & Vector Indexing (`rag_knowledge_base_creation.py`)**
   - Combines **5 curated anchor documents** (reserve identity, nature guide, Casino Mollo history, visiting hours/tickets, and directions) with the scraped dataset.
   - Applies MD5-hash deduplication and boilerplate filtering, generates embeddings using `sentence-transformers/all-MiniLM-L6-v2`, and persists the vector store locally in **ChromaDB** (`./chroma_db`).

3. **FastAPI RAG Backend (`api_server.py`)**
   - Exposes a `POST /chat` endpoint accepting `{ "userID", "message" }`.
   - Normalizes entity aliases via regex (`normalize_query`) so variants like *"the park"*, *"Casino Mollo"*, and *"Sila Giants"* resolve to `"I Giganti della Sila"` without overwriting `"Sila National Park"`.
   - Retrieves the top `k=5` chunks from ChromaDB and generates grounded, concise responses via **Groq API** (`llama-3.3-70b-versatile`, `temperature=0.1`).
   - Enforces prompt-injection guardrails (treating retrieved `<context>` strictly as reference data) with a graceful fallback message containing official reserve contact info when context is insufficient.
   - Logs queries, retrieved sources, and response latency to **Amazon DynamoDB** (`smartpark_chats`, `eu-north-1`) with non-blocking exception handling.

4. **Cloud Deployment**
   - Deployed the FastAPI service (`smart_park_chatbot`) on an **Amazon EC2** instance (`t3.micro`, Ubuntu 24.04 LTS, `eu-north-1`) inside a Python virtual environment with CPU-only PyTorch and persistent `screen` execution. *(Instance IPs, keys, and setup screenshots are intentionally omitted for security.)*

---

## Tech Stack

- **Backend & API:** Python, FastAPI, Pydantic, Uvicorn
- **RAG & NLP:** LangChain, ChromaDB, Hugging Face (`all-MiniLM-L6-v2`), Groq (`llama-3.3-70b-versatile`)
- **Data Pipeline:** Requests, BeautifulSoup4, `deep-translator`
- **Cloud & Storage:** Amazon EC2, Amazon DynamoDB (`boto3`)

---

## Running Locally

```bash
# 1. Create virtual environment & install dependencies
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Replace the placeholder key in chatbot/api_server.py with your Groq API key
#    (Recommended: load it from an environment variable such as GROQ_API_KEY)

# 3. Scrape sources & build the ChromaDB index
cd chatbot
python scrap.py
python rag_knowledge_base_creation.py

# 4. Start the API server
uvicorn api_server:app --host 0.0.0.0 --port 8000
```

Test request:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"userID": "demo_user", "message": "What is the most interesting thing about this park?"}'
```

*(If AWS credentials are not configured locally, DynamoDB errors are caught gracefully and the API still returns the generated response.)*

---

## Related Publication

This assistant was developed as part of work connected to our published paper on **I Giganti della Sila**:
- **Paper:** *An Edge–Cloud Digital Twin Platform for Intelligent Smart Park Services* — **2026 IEEE Smart World Congress (SWC)**
- **IEEE Xplore:** https://ieeexplore.ieee.org/document/11764067
- **DOI:** `10.1109/SWC69865.2026.11764067`
