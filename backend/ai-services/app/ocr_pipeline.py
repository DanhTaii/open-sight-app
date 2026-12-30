"""DLA → TD → TR and JSON assembly only. No text correction or summarization."""
import numpy as np
from PIL import ImageOps

from features.dla.services import dla_service
from features.ocr.services import ocr_service
from features.td.services import td_service
from shared.inference_lock import inference_lock


def _mean(items, key):
    values = [float(item[key]) for item in items if item.get(key) is not None]
    return round(sum(values) / len(values), 4) if values else 0.0


def assemble_ocr_json(filename, size, layout_items, detected_lines, text_regions, text_only=False):
    """Group recognized lines under layout blocks, preserving lines outside DLA boxes."""
    grouped = {item["id"]: [] for item in layout_items}
    orphans = []
    for region in text_regions:
        if not region.get("text", "").strip():
            continue
        if region.get("layout_id") in grouped:
            grouped[region["layout_id"]].append(region)
        else:
            orphans.append(region)

    layout = []
    for item in layout_items:
        lines = sorted(grouped[item["id"]], key=lambda r: (r["bbox"][1], r["bbox"][0]))
        layout.append({
            "id": item["id"], "type": item["type"], "bbox": item["bbox"],
            "score": float(item["score"]), "order": len(layout),
            "text": " ".join(r["text"].strip() for r in lines),
        })
    next_id = max((item["id"] for item in layout), default=-1) + 1
    for region in sorted(orphans, key=lambda r: (r["bbox"][1], r["bbox"][0])):
        layout.append({
            "id": next_id, "type": "text", "bbox": region["bbox"],
            "score": None, "order": len(layout), "text": region["text"].strip(),
        })
        next_id += 1

    full_text = "\n".join(item["text"] for item in layout if item["text"])
    if text_only:
        return {"full_text": full_text}
    width, height = size
    return {
        "image": {"filename": filename, "width": int(width), "height": int(height)},
        "metrics": {
            "1_layout_confidence": _mean(layout_items, "score"),
            "2_text_detection_confidence": _mean(detected_lines, "det_score"),
            "3_text_recognition_confidence": _mean(text_regions, "rec_score"),
            "5_summary_model_confidence": None,
            "5_summary_grounding_score": None,
            "total_detected_lines": len(detected_lines),
        },
        "doc_type": None,
        "summary_mode": None,
        "speech_summary": None,
        "full_text": full_text,
        "layout": layout,
    }


def process_ocr_pipeline(pil_image, filename="uploaded_image", text_only=False):
    # Coordinates refer to the orientation reported in the returned image metadata.
    image = ImageOps.exif_transpose(pil_image).convert("RGB")
    original = np.array(image)
    with inference_lock:
        layout_items, _ = dla_service.dla_handle(original, image, notebook=True)
        lines, _ = td_service.text_detection_handle(
            original, image, layout_items, strategy="page", notebook=True
        )
        regions, _ = ocr_service.text_recognition_handle(
            original, lines, include_scores=not text_only, padding=4
        )
        return assemble_ocr_json(filename, image.size, layout_items, lines, regions, text_only=text_only)
