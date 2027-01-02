"""Text analysis tools — word count, text stats, data sort, summarize, pattern match, date info, JSON format."""

import re
import json
import math
from collections import defaultdict
from datetime import datetime

def word_count(text: str) -> dict:
    """Count words, characters, and sentences in text."""
    words = re.findall(r'\b\w+\b', text)
    sentences = re.split(r'[.!?]+', text)
    sentences = [s for s in sentences if s.strip()]
    return {
        "words": len(words),
        "characters": len(text),
        "sentences": len(sentences),
        "avg_word_length": round(sum(len(w) for w in words) / len(words), 2) if words else 0
    }

def text_stats(text: str) -> dict:
    """Analyze text: word frequency, average word length, reading time."""
    words = re.findall(r'\b\w+\b', text.lower())
    freq = defaultdict(int)
    for w in words:
        freq[w] += 1
    top_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
    avg_len = sum(len(w) for w in words) / len(words) if words else 0
    reading_time = len(words) / 200
    return {
        "total_words": len(words),
        "unique_words": len(freq),
        "avg_word_length": round(avg_len, 2),
        "reading_time_minutes": round(reading_time, 2),
        "top_words": top_words
    }

def data_sort(values: str) -> dict:
    """Sort a list of numbers or strings."""
    try:
        items = [float(v) for v in values.split(",") if v.strip()]
        sorted_items = sorted(items)
        return {"sorted": sorted_items, "type": "numeric", "input": items}
    except ValueError:
        items = [v.strip() for v in values.split(",") if v.strip()]
        sorted_items = sorted(items)
        return {"sorted": sorted_items, "type": "alphabetic", "input": items}

def json_format(json_string: str) -> dict:
    """Format and validate JSON."""
    try:
        data = json.loads(json_string)
        return {"formatted": json.dumps(data, indent=2), "valid": True, "type": type(data).__name__}
    except json.JSONDecodeError as e:
        return {"valid": False, "error": str(e)}

def summarize(text: str) -> dict:
    """Summarize text by extracting key sentences."""
    sentences = re.split(r'(?<=[.!?]) +', text)
    if len(sentences) <= 3:
        return {"summary": text, "original_sentences": len(sentences)}

    words = re.findall(r'\w+', text.lower())
    freq = defaultdict(int)
    for w in words:
        freq[w] += 1

    scored = []
    for i, s in enumerate(sentences):
        score = sum(freq.get(w, 0) for w in re.findall(r'\w+', s.lower()))
        scored.append((score, i, s))

    top = sorted(scored, key=lambda x: x[0], reverse=True)[:3]
    top_indices = [x[1] for x in sorted(top, key=lambda x: x[1])]
    summary = " ".join(sentences[i] for i in top_indices)

    return {"summary": summary, "original_sentences": len(sentences), "summary_sentences": len(top_indices)}

def pattern_match(text: str, pattern: str) -> dict:
    """Find all matches of a regex pattern in text."""
    try:
        matches = re.findall(pattern, text)
        return {"pattern": pattern, "matches": matches, "count": len(matches)}
    except re.error as e:
        return {"error": f"Invalid regex: {str(e)}"}

def date_info(_: str = "") -> dict:
    """Get current date, time, and day information."""
    now = datetime.now()
    return {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "day": now.strftime("%A"),
        "month": now.strftime("%B"),
        "timestamp": now.isoformat()
    }
