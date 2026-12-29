"""Turn one page of text into small chunks."""
import re

MAX_WORDS = 90
TABLE_ROW = re.compile(r"\s\d[\d,]*\s+\d[\d,]*$")   # ends in two numbers
SENTENCE = re.compile(r"(?<=[a-z)][.!?])\s+(?=[A-Z])")


def _units(text, seen):
    """Split text into lines and sentences, dropping repeated prose sentences."""
    units, para = [], []

    def end_para():
        for s in SENTENCE.split(" ".join(para)):
            if s and s not in seen:
                seen.add(s)
                units.append(s)
        para.clear()

    for line in text.splitlines():
        line = " ".join(line.split())
        if not line or re.fullmatch(r"Page \d+", line):
            continue
        own_line = (line.startswith(("|", "#")) or re.match(r"\d+\. ", line)
                    or TABLE_ROW.search(line)
                    or (len(line) < 50 and line[-1] not in ".!?,"))
        if own_line:
            end_para()
            units.append(line)
        else:
            para.append(line)
    end_para()
    return units


def chunk_pages(pages):
    """Return [{"page": n, "text": ...}]. Table chunks keep their header row."""
    chunks, seen = [], set()
    for p in pages:
        buf, count, header, previous = [], 0, None, None
        for unit in _units(p["text"], seen):
            is_row = bool(TABLE_ROW.search(unit))
            if is_row and not (previous and TABLE_ROW.search(previous)):
                header = previous
            size = len(unit.split())
            if buf and count + size > MAX_WORDS:
                chunks.append({"page": p["page"], "text": "\n".join(buf)})
                buf = [header] if is_row and header else [previous]
                count = len(buf[0].split())
            buf.append(unit)
            count += size
            previous = unit
        if buf:
            chunks.append({"page": p["page"], "text": "\n".join(buf)})
    return chunks
