"""
Finds the text to give the model.
1. Disease named in the question  -> that whole file (nothing gets cut off).
2. Otherwise the classifier label -> that whole file.
3. No label, or label is "other"  -> embedding search over all chunks too.
"""
import hashlib
import json
import re
import threading
import unicodedata

import chromadb
from chromadb.config import Settings

from . import settings
from .documents import chunk, load_documents

_model = None
_collection = None
_lock = threading.Lock()


def labels():
    return json.loads(settings.LABELS_PATH.read_text(encoding="utf-8"))


def _norm(text):
    return re.sub(r"[\s\-_]+", "", unicodedata.normalize("NFC", text)).lower()


def named_in(question):
    """Labels whose name appears in the question. Longest names are matched first."""
    q = _norm(question)
    pairs = sorted(((_norm(a), key) for key, v in labels().items() for a in v["aliases"]),
                   key=lambda p: -len(p[0]))
    found = []
    for alias, key in pairs:
        if alias in q:
            q = q.replace(alias, "|")  # "সরু বাদামি দাগ" must not also match "বাদামি দাগ"
            if key not in found:
                found.append(key)
    return found[:3]


def _embed(texts):
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(settings.EMBED_MODEL)
    return _model.encode(texts, normalize_embeddings=True, batch_size=8).tolist()


def _fingerprint(chunks):
    data = settings.EMBED_MODEL + "".join(c["file"] + c["text"] for c in chunks)
    return hashlib.sha256(data.encode()).hexdigest()


def build_index(force=False):
    """Returns the Chroma collection. Rebuilds only when the files or the model changed."""
    global _collection
    with _lock:
        if _collection is not None and not force:
            return _collection
        chunks = chunk(load_documents())
        stamp = _fingerprint(chunks)
        settings.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(settings.CHROMA_DIR),
                                           settings=Settings(anonymized_telemetry=False))
        # embedding_function=None: we always pass our own BGE-M3 vectors
        col = client.get_or_create_collection(
            settings.COLLECTION, embedding_function=None, metadata={"hnsw:space": "cosine"})
        # ids carry the stamp, so a half-built or outdated index is detected
        ids = [f"{stamp[:12]}-{i}" for i in range(len(chunks))]
        if force or set(col.get(include=[])["ids"]) != set(ids):
            vectors = _embed([c["text"] for c in chunks])  # embed first, then replace
            client.delete_collection(settings.COLLECTION)
            col = client.create_collection(
                settings.COLLECTION, embedding_function=None, metadata={"hnsw:space": "cosine"})
            col.add(ids=ids, embeddings=vectors,
                    documents=[c["text"] for c in chunks],
                    metadatas=[{"file": c["file"]} for c in chunks])
        _collection = col
        return col


def search(question, k=settings.TOP_K):
    res = build_index().query(query_embeddings=_embed([question]), n_results=k,
                              include=["documents", "metadatas", "distances"])
    return [(1 - dist, {"file": meta["file"], "text": text}) for text, meta, dist in
            zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]


def retrieve(question, label=None):
    """Returns (context text, list of source titles)."""
    table, docs = labels(), load_documents()
    targets = named_in(question)
    if not targets and label in table:
        targets = [label]

    # match by file name, so a nested folder does not silently give empty text
    by_name = {name.rsplit("/", 1)[-1]: doc for name, doc in docs.items()}
    parts, titles = [], []
    for key in targets:
        doc = by_name.get(table[key]["file"].rsplit("/", 1)[-1])
        if doc:
            parts.append(doc["text"])
            titles.append(doc["title"])

    if not targets or targets == ["other"]:
        for _, c in search(question):
            parts.append(c["text"])
            title = docs[c["file"]]["title"]
            if title not in titles:
                titles.append(title)

    return "\n\n---\n\n".join(parts), titles[:4]