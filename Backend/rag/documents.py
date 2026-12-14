"""Reads the Markdown knowledge base and cuts it into chunks."""
import re
import unicodedata

from . import settings

# Lines naming these never reach the model, even if a new file mentions them.
BANNED = re.compile(unicodedata.normalize(
    "NFC", r"carbofuran|কার্বোফুরান|ফুরাডান|কুরাটার|furadan|paraquat|প্যারাকোয়াট"), re.I)
CITATION = re.compile(r"\[[০-৯0-9]+\]")
MAX_CHARS = 900


def clean(text):
    text = unicodedata.normalize("NFC", text)
    return "\n".join(CITATION.sub("", ln) for ln in text.splitlines() if not BANNED.search(ln))


def load_documents():
    """{relative path: {"title": str, "text": str}} without reference lists."""
    docs = {}
    for path in sorted(settings.KB_DIR.rglob("*.md")):
        if path.name == "README.md":
            continue
        raw = clean(path.read_text(encoding="utf-8-sig"))
        title = raw.splitlines()[0].lstrip("# ").strip()
        sections = re.split(r"(?m)^(?=## )", raw)
        body = "".join(s for s in sections if "তথ্যসূত্র" not in s.split("\n", 1)[0])
        docs[path.relative_to(settings.KB_DIR).as_posix()] = {"title": title, "text": body.strip()}
    return docs


def chunk(docs):
    """One chunk per ## section, long sections split by line. Each keeps its headings."""
    chunks = []
    for file, doc in docs.items():
        for section in re.split(r"(?m)^(?=## )", doc["text"]):
            if not section.startswith("## "):
                continue
            heading, _, body = section.partition("\n")
            head = f"{doc['title']}\n{heading}"
            part, sub = [], ""
            for line in body.splitlines():
                if line.startswith("### "):
                    sub = line
                if part and len("\n".join(part)) + len(line) > MAX_CHARS:
                    chunks.append({"file": file, "text": head + "\n" + "\n".join(part)})
                    part = [sub] if sub and sub != line else []
                part.append(line)
            if "".join(part).strip():
                chunks.append({"file": file, "text": head + "\n" + "\n".join(part)})
    return chunks

def references(titles):
    """Reference lines (the তথ্যসূত্র section) of the files with these titles."""
    found = []
    for path in sorted(settings.KB_DIR.rglob("*.md")):
        text = clean(path.read_text(encoding="utf-8-sig"))
        if not text or text.splitlines()[0].lstrip("# ").strip() not in titles:
            continue
        for section in re.split(r"(?m)^(?=## )", text):
            if "তথ্যসূত্র" not in section.split("\n", 1)[0]:
                continue
            for line in section.splitlines()[1:]:
                ref = re.sub(r"^\s*(?:[-*]|[০-৯0-9]+[.।])\s*", "", line).strip()
                if ref and ref not in found:
                    found.append(ref)
    return found