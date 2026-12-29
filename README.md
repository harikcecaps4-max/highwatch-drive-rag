# highwatch-drive-rag
# Nimbus RAG — Google Drive Q&A API

**Demo Video:** https://drive.google.com/file/d/1PFGVNGJyBcDMNyLrca_UsVTFaJ1GckIm/view?usp=sharing 

## Architecture
- `connectors/` — Google Drive service account client & recursive folder listing
- `processing/` — PDF/Doc/TXT extraction, OCR fallback, cleaning, and chunking
- `embedding/` & `search/` — Embeddings, SQLite/FAISS storage, and incremental sync
- `api/` — FastAPI server (`POST /sync-drive`, `POST /ask`)

## Setup
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DRIVE_FOLDER_ID=1z19AGOiIbfQzjnB04rn2kCxZnjCppio1
export ADMIN_KEY=your-secret
uvicorn api.main:app
