import sys

from connectors.drive import client, list_files
from processing.extract import extract

drive = client()
for f in list_files(drive, sys.argv[1]):
    try:
        text = " ".join(p["text"] for p in extract(drive, f))
        print(f"OK    {f['path']} ({len(text)} chars): {text[:70]!r}")
    except Exception as e:  # one bad file must not stop the sync
        print(f"SKIP  {f['path']}: {type(e).__name__}: {e}")