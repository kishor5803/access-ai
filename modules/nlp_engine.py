import re
from collections import Counter

STOP = set("""the a an and or but if then is are was were be been being to of in on for with as at by from this that these those it its we you your they their he she i our""".split())

def _sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?।])\s+', text or "") if len(s.strip()) > 20]

def keywords(text, limit=10):
    words = re.findall(r"\b[\w'-]{3,}\b", (text or "").lower())
    counts = Counter(w for w in words if w not in STOP and not w.isdigit())
    return [w for w, _ in counts.most_common(limit)]

def summarize(text, max_sentences=4):
    sentences = _sentences(text)
    if not sentences:
        return (text or "")[:500]
    terms = set(keywords(text, 30))
    scored = []
    for i, sentence in enumerate(sentences):
        ws = re.findall(r"\b[\w'-]{3,}\b", sentence.lower())
        score = sum(1 for w in ws if w in terms) / max(len(ws), 1)
        scored.append((score, i, sentence))
    chosen = sorted(sorted(scored, reverse=True)[:max_sentences], key=lambda x: x[1])
    return " ".join(item[2] for item in chosen)

def make_questions(text, limit=5):
    keys = keywords(text, limit)
    return [f"What is the significance of {word} in this lecture?" for word in keys]

def answer_from_text(text, question):
    if not text.strip():
        return "There is no lecture content available yet. Save a transcript first."
    q_terms = set(keywords(question, 12))
    sentences = _sentences(text)
    if not sentences:
        return text[:600]
    ranked = []
    for sentence in sentences:
        terms = set(keywords(sentence, 40))
        overlap = len(q_terms & terms)
        ranked.append((overlap, sentence))
    ranked.sort(reverse=True)
    useful = [s for score, s in ranked[:3] if score > 0]
    if not useful:
        return "I could not find a direct answer in this lecture. Try asking with a topic or keyword from the transcript."
    return "Based on the saved lecture: " + " ".join(useful)
