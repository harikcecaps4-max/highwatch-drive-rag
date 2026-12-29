import os
import secrets
import threading

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from api.llm import REFUSAL, generate
from search.store import search
from search.sync import sync

FOLDER_ID = os.getenv("DRIVE_FOLDER_ID")
ADMIN_KEY = os.getenv("ADMIN_KEY")
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.60"))  # weaker than this: refuse
MARGIN = float(os.getenv("MARGIN", "0.08"))        # keep chunks near the best one

app = FastAPI(title="Drive RAG")
sync_lock = threading.Lock()
cache = {}


class Question(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    include_archive: bool = False


@app.post("/sync-drive")
def sync_drive():
    if not FOLDER_ID:
        raise HTTPException(500, "DRIVE_FOLDER_ID is not set")
    if not sync_lock.acquire(blocking=False):
        raise HTTPException(409, "A sync is already running")
    try:
        report = sync(FOLDER_ID)
        cache.clear()  # documents may have changed
        return report
    except Exception as e:
        raise HTTPException(502, f"Drive sync failed: {type(e).__name__}")
    finally:
        sync_lock.release()


@app.post("/ask")
def ask(q: Question, x_admin_key: str | None = Header(default=None)):
    query = q.query.strip()
    if len(query) < 2:
        raise HTTPException(422, "Question is empty")
    # restricted files are searchable only with the admin key
    admin = bool(ADMIN_KEY and x_admin_key
                 and secrets.compare_digest(x_admin_key.encode(), ADMIN_KEY.encode()))
    key = (query.lower(), admin, q.include_archive)
    if key in cache:
        return cache[key]

    hits = search(query, k=4, include_restricted=admin,
                  include_archive=q.include_archive)
    result = {"answer": REFUSAL, "sources": []}
    if hits and hits[0]["score"] >= MIN_SCORE:
        used = [h for h in hits if h["score"] >= hits[0]["score"] - MARGIN]
        try:
            answer = generate(query, used)
        except httpx.HTTPError:
            raise HTTPException(503, "Model unavailable. Is Ollama running?")
        if "couldn't find that" not in answer.lower():
            result = {"answer": answer,
                      "sources": list(dict.fromkeys(h["file_name"] for h in used))}
    cache[key] = result
    return result
