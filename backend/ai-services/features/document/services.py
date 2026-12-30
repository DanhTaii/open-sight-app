"""Document routing and extractive reading aids. No text is generated for missing fields."""

import re
import unicodedata
from collections import Counter

SUPPORTED_TYPES = {"auto", "long_text", "invoice", "table"}
MIN_LONG_TEXT = 250


def fold(text):
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def classify_document(text, layout):
    normalized = fold(text)
    invoice_signals = [
        r"\bhoa don\b", r"\btong (?:cong|tien|thanh toan)\b",
        r"\b(?:thanh tien|don gia)\b", r"\b(?:ma|so) hoa don\b",
        r"\b(?:vat|thue suat|nguoi mua)\b", r"\b(?:invoice|receipt|total)\b",
    ]
    hits = sum(bool(re.search(pattern, normalized)) for pattern in invoice_signals)
    if hits >= 2:
        return "invoice"
    if any(item.get("type") == "table" for item in layout) and text.strip():
        return "table"
    if len(text.strip()) >= MIN_LONG_TEXT:
        return "long_text"
    return "unknown"


def summarize(text, max_sentences=4, max_chars=800):
    # Extract complete sentences in their original order. Short inputs need no summary.
    normalized = " ".join(text.split())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?。])\s+", normalized) if s.strip()]
    if len(sentences) < 2:
        sentences = [s.strip() for s in text.splitlines() if s.strip()]
    if len(sentences) <= 2:
        return " ".join(sentences)[:max_chars].strip()
    stop = set("va la cua co cho mot cac nhung duoc trong voi tu ve tai thi de khi nay da".split())
    def tokens(sentence):
        return [w for w in re.findall(r"\w+", fold(sentence)) if len(w) > 1 and w not in stop]
    words = Counter(w for sentence in sentences for w in tokens(sentence))
    ranked = []
    for i, sentence in enumerate(sentences):
        terms = tokens(sentence)
        if terms:
            score = sum(words[w] for w in set(terms)) / (len(terms) ** 0.5)
            ranked.append((score, i))
    selected = []
    size = 0
    for _, i in sorted(ranked, reverse=True):
        if size + len(sentences[i]) + 1 <= max_chars:
            selected.append(i)
            size += len(sentences[i]) + 1
        if len(selected) >= max_sentences:
            break
    if not selected:
        return sentences[0][:max_chars].strip()
    return " ".join(sentences[i] for i in sorted(selected))


def invoice_fields(text):
    # Keep source lines verbatim; OCR errors can affect amounts.
    patterns = {
        "total": r"\b(?:tong cong|tong tien|tong thanh toan|grand total|total)\b",
        "date": r"\b(?:ngay|date)\b.*\d",
        "number": r"\b(?:so hoa don|ma hoa don|invoice no)\b",
    }
    return {key: next((line.strip() for line in text.splitlines()
                       if re.search(pattern, fold(line))), None)
            for key, pattern in patterns.items()}


def table_rows(layout, regions):
    # Group OCR regions by vertical overlap within each detected table. Cells may be merged.
    result = []
    for block in layout:
        if block.get("type") != "table":
            continue
        lines = sorted((r for r in regions if r.get("layout_id") == block["id"]
                        and r.get("text", "").strip()), key=lambda r: r["bbox"][1])
        rows = []
        for line in lines:
            _, top, _, bottom = line["bbox"]
            if rows and min(bottom, rows[-1]["bottom"]) - max(top, rows[-1]["top"]) >= 0.5 * min(bottom-top, rows[-1]["bottom"]-rows[-1]["top"]):
                rows[-1]["items"].append(line)
                rows[-1]["top"] = min(rows[-1]["top"], top)
                rows[-1]["bottom"] = max(rows[-1]["bottom"], bottom)
            else:
                rows.append({"top": top, "bottom": bottom, "items": [line]})
        result.append([" | ".join(r["text"].strip() for r in sorted(row["items"], key=lambda r: r["bbox"][0]))
                       for row in rows])
    return result


def document_metadata(text, layout, regions, mode="auto"):
    if mode not in SUPPORTED_TYPES:
        raise ValueError("Chế độ tài liệu không hợp lệ.")
    detected = classify_document(text, layout)
    effective = detected if mode == "auto" else mode
    rows = table_rows(layout, regions) if effective == "table" else []
    if effective == "table" and not any(rows) and regions:
        # Manual table mode can still group lines when layout detection misses the table.
        all_regions = [{**region, "layout_id": 0} for region in regions]
        rows = table_rows([{"id": 0, "type": "table"}], all_regions)
    return {
        "doc_type": detected,
        "effective_type": effective,
        "summary": summarize(text) if effective == "long_text" else None,
        "invoice_fields": invoice_fields(text) if effective == "invoice" else None,
        "table_rows": rows,
    }
