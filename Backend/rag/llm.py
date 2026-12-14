import re

import httpx

from . import settings

SYSTEM = """তুমি বাংলাদেশের ধান চাষিদের সহায়ক। নিয়ম:
১. শুধু নিচের "তথ্য" অংশ থেকে উত্তর দাও। নিজের জ্ঞান থেকে কিছু যোগ করবে না।
২. উত্তর তথ্যে না থাকলে বলো: "এই তথ্য আমার কাছে নেই। উপসহকারী কৃষি কর্মকর্তার পরামর্শ নিন।"
৩. ওষুধের নাম ও মাত্রা হুবহু তথ্য থেকে নেবে। হিসাব করে বা অনুমান করে মাত্রা বদলাবে না। যা "যাচাই করা যায়নি" বা অন্য দেশের বলে লেখা, তা সুপারিশ করবে না।
৪. ওষুধের কথা বললে সঙ্গে নিরাপত্তার কথা সংক্ষেপে বলো।
৫. সহজ বাংলায় ছোট উত্তর দাও। টেবিল বা markdown চিহ্ন ব্যবহার করবে না।
৬. রোগ নির্ণয় নিশ্চিত কি না, সে বিষয়ে কোনো মন্তব্য যোগ করবে না। সরাসরি প্রশ্নের উত্তর দাও।"""


class LLMError(Exception):
    pass


NO_INFO = "এই তথ্য আমার কাছে নেই। উপসহকারী কৃষি কর্মকর্তার পরামর্শ নিন।"
BLOCKED = "উত্তরে এমন সংখ্যা বা মাত্রা এসেছিল যা আমার তথ্যে নেই, তাই দেখানো হলো না। আবার প্রশ্ন করুন বা কৃষি কর্মকর্তার পরামর্শ নিন।"


def _numbers(text):
    text = text.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    text = re.sub(r"(?m)^\s*\d+[.)।]\s+", "", text)  # list numbering is not a dose
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def ask(question, context, detected=None):
    if not context.strip():  # never let the model answer from memory
        return NO_INFO
    if not settings.GEMINI_API_KEY:
        raise LLMError("GEMINI_API_KEY পাওয়া যায়নি। backend/.env ফাইল দেখুন।")
    note = f"\n\nছবি থেকে মডেলের অনুমান : {detected}" if detected else ""
    body = {
        "system_instruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": [
            {"text": f"তথ্য:\n{context}{note}\n\nপ্রশ্ন: {question}"}]}],
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    try:
        r = httpx.post(url, json=body, headers={"x-goog-api-key": settings.GEMINI_API_KEY}, timeout=60)
    except httpx.HTTPError as e:
        raise LLMError("ইন্টারনেট সংযোগ বা Gemini সার্ভারে সমস্যা।") from e
    if r.status_code == 429:
        raise LLMError("ফ্রি সীমা শেষ হয়েছে। কিছুক্ষণ পরে চেষ্টা করুন।")
    if r.status_code != 200:
        print("Gemini error", r.status_code, r.text[:500])
        raise LLMError(f"Gemini ত্রুটি ({r.status_code})। টার্মিনাল দেখুন।")
    try:
        parts = r.json()["candidates"][0]["content"]["parts"]
        answer = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    except (KeyError, IndexError) as e:
        raise LLMError("উত্তর তৈরি করা যায়নি। প্রশ্নটি অন্যভাবে করুন।") from e
    extra = _numbers(answer) - _numbers(context + " " + question)
    if extra:
        print("Blocked answer, numbers not in the files:", extra)
        return BLOCKED
    return answer