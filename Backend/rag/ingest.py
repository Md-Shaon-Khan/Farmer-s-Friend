"""Build or rebuild the ChromaDB index:  python -m rag.ingest"""
from . import settings
from .retriever import build_index

if __name__ == "__main__":
    print("Embedding the knowledge base with", settings.EMBED_MODEL, "...")
    print("Done:", build_index(force=True).count(), "chunks saved in", settings.CHROMA_DIR)
