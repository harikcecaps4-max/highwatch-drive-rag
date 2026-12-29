"""Incremental sync: only new or changed files are processed again."""
import sys

from connectors.drive import client, list_files
from embedding.embed import embed_documents
from processing.chunk import chunk_pages
from processing.extract import Skip, extract
from search import store


def sync(folder_id):
    drive, con = client(), store.connect()
    old = store.known_docs(con)
    files = list_files(drive, folder_id)
    report = {"added": [], "updated": [], "unchanged": 0,
              "deleted": [], "skipped": [], "failed": []}
    for f in files:
        before = old.get(f["id"])
        if before and (before["modified"], before["path"]) == (
                f["modifiedTime"], f["path"]):
            report["unchanged"] += 1
            continue
        try:
            chunks = chunk_pages(extract(drive, f))
            vectors = embed_documents(
                [f"{f['name']}\n{c['text']}" for c in chunks])
            store.save_doc(con, f, "indexed", chunks, vectors)
            report["updated" if before else "added"].append(f["path"])
        except Skip as e:  # permanent problem: remember it and drop old chunks
            store.save_doc(con, f, f"skipped: {e}")
            report["skipped"].append(f"{f['path']} ({e})")
        except Exception as e:  # temporary problem: try again next sync
            report["failed"].append(f"{f['path']} ({type(e).__name__}: {e})")
    current = {f["id"] for f in files}
    with con:
        for doc_id, doc in old.items():
            if doc_id not in current:
                store.delete_doc(con, doc_id)
                report["deleted"].append(doc["path"])
    con.close()
    return report


if __name__ == "__main__":
    for key, value in sync(sys.argv[1]).items():
        print(f"{key}: {value}")
