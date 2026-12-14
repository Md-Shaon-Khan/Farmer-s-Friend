"""Check retrieval without Gemini:  python -m rag.test_retrieval"""
from .retriever import named_in, search

QUESTIONS = [
    "ধানের পাতায় চোখের মতো দাগ হয়েছে",
    "পাতার আগা থেকে শুকিয়ে হলুদ হয়ে যাচ্ছে",
    "গাছ খাটো, পাতা কমলা হলুদ",
    "পানির কাছে খোলে সাপের চামড়ার মতো দাগ",
    "ধানের দানায় হলুদ সবুজ গুটি",
    "চারা অস্বাভাবিক লম্বা ও ফ্যাকাসে",
    "ব্লাস্ট রোগে কী ওষুধ দেব?",
]

for q in QUESTIONS:
    print(f"\nপ্রশ্ন: {q}")
    if named_in(q):
        print("  নাম পাওয়া গেছে:", named_in(q))
        continue
    for score, c in search(q, 3):
        print(f"  {score:.3f}  {c['file']}  |  {c['text'].splitlines()[1]}")
