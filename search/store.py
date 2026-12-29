"""SQLite keeps files, chunks and vectors. FAISS does the similarity search."""
import os
import re
import sqlite3

import faiss
import numpy as np

from embedding.embed import embed_query

faiss.omp_set_num_threads(1)
DB = "data/index.db"


def connect():
    os.makedirs("data", exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS docs(doc_id TEXT PRIMARY KEY, "
                "file_name TEXT, path TEXT, modified TEXT, status TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS chunks(doc_id TEXT, page INTEGER, "
                "text TEXT, vector BLOB)")
    return con


def known_docs(con):
    return {r["doc_id"]: dict(r) for r in con.execute("SELECT * FROM docs")}


def delete_doc(con, doc_id):
    con.execute("DELETE FROM chunks WHERE doc_id=?", (doc_id,))
    con.execute("DELETE FROM docs WHERE doc_id=?", (doc_id,))


def save_doc(con, f, status, chunks=(), vectors=()):
    """Replace everything stored for one file, in a single transaction."""
    with con:
        delete_doc(con, f["id"])
        con.execute("INSERT INTO docs VALUES (?,?,?,?,?)",
                    (f["id"], f["name"], f["path"], f["modifiedTime"], status))
        for c, v in zip(chunks, vectors):
            con.execute("INSERT INTO chunks VALUES (?,?,?,?)",
                        (f["id"], c["page"], c["text"],
                         np.asarray(v, dtype="float32").tobytes()))


def _words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def search(query, k=4, include_restricted=False, include_archive=False):
    con = connect()
    rows = [dict(r) for r in con.execute(
        "SELECT c.*, d.file_name, d.path FROM chunks c JOIN docs d USING(doc_id)")]
    con.close()
    # metadata filtering happens before the search, so hidden text never leaks
    rows = [r for r in rows
            if (include_restricted or not r["path"].startswith("Restricted/"))
            and (include_archive or not r["path"].startswith("Archive/"))]
    if not rows:
        return []
    vectors = np.stack([np.frombuffer(r["vector"], dtype="float32") for r in rows])
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    scores, ids = index.search(np.asarray(embed_query(query), dtype="float32"),
                               len(rows))
    q = _words(query)
    hits = []
    for score, i in zip(scores[0], ids[0]):
        r = rows[i]
        # small keyword bonus helps with exact codes such as G7 or SOP-SEC-014
        overlap = len(q & _words(r["file_name"] + " " + r["text"])) / max(len(q), 1)
        hits.append({"doc_id": r["doc_id"], "file_name": r["file_name"],
                     "path": r["path"], "page": r["page"], "text": r["text"],
                     "source": "gdrive", "similarity": float(score),
                     "score": float(score) + 0.2 * overlap})
    hits.sort(key=lambda h: -h["score"])
    unique, seen = [], set()
    for h in hits:
        if h["text"] not in seen:
            seen.add(h["text"])
            unique.append(h)
    return unique[:k]
