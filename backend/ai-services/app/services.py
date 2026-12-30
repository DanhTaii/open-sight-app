import numpy as np
from PIL import Image
from time import perf_counter

from features.dla.services import dla_service
from features.ocr.services import ocr_service
from features.td.services import td_service
from features.document.services import document_metadata
from shared.ocr_config import DET_MODEL, DET_STRATEGY, LAYOUT_MODEL, LAYOUT_POLICY, REC_BATCH_SIZE, REC_DECODE
from shared.layout_routing import assign_recognized_layout, simple_single_column
from shared.inference_lock import inference_lock


def _ms(start):
    return round((perf_counter() - start) * 1000, 2)


def _mean_score(items, score_key):
    scores = [float(item[score_key]) for item in items if item.get(score_key) is not None]
    return round(sum(scores) / len(scores), 4) if scores else None


def process_document_pipeline(pil_image: Image.Image, filename: str = "uploaded_image", mode: str = "auto"):
    queued = perf_counter()
    # The shared Paddle predictors are reused. Serialize requests to avoid
    # competing inference threads and concurrent access to the same predictor.
    with inference_lock:
        queue_ms = _ms(queued)
        result = _process_document(pil_image, filename, mode)
        result["metrics"]["timings_ms"]["queue"] = queue_ms
        return result


def _process_document(pil_image, filename, mode):
    started = perf_counter()
    timings = {}
    image = pil_image.convert("RGB")
    original = np.array(image)
    timings["prepare"] = _ms(started)

    # In page mode, detect and recognize first. Layout is optional for simple prose.
    stage = perf_counter()
    deferred_layout = LAYOUT_POLICY == "auto" and DET_STRATEGY == "page"
    layout_used = not deferred_layout and (LAYOUT_POLICY == "always" or
                                           (LAYOUT_POLICY == "auto" and mode != "long_text"))
    if layout_used:
        layout_items, _layout_image = dla_service.dla_handle(original, image)
    else:
        width, height = image.size
        layout_items = [{"id": 0, "type": "text", "bbox": [0, 0, width, height], "score": 0.0}]
    timings["layout"] = _ms(stage)

    # Text detection runs once for the page in the default strategy.
    stage = perf_counter()
    detected_lines, _detection_image = td_service.text_detection_handle(
        original, image, layout_items
    )
    timings["text_detection"] = _ms(stage)

    # Recognition uses bounded batches.
    stage = perf_counter()
    text_regions, _recognition_gallery = ocr_service.text_recognition_handle(
        original, detected_lines
    )
    timings["recognition"] = _ms(stage)

    stage = perf_counter()
    if deferred_layout:
        text = "\n".join(r["text"] for r in text_regions)
        simple = not text.strip() or mode == "long_text" or (mode == "auto" and
                                         simple_single_column(text, text_regions, image.width))
        if not simple:
            layout_items, _layout_image = dla_service.dla_handle(original, image)
            assign_recognized_layout(detected_lines, text_regions, layout_items)
            layout_used = True
        timings["layout"] = round(timings["layout"] + _ms(stage), 2)

    stage = perf_counter()
    # Ghép các dòng OCR về đúng khối layout để client có thể hiển thị theo cấu trúc.
    text_by_layout = {}
    for region in text_regions:
        text = region.get("text", "").strip()
        if text:
            text_by_layout.setdefault(region["layout_id"], []).append(text)

    layout = [
        {
            "id": item["id"],
            "type": item["type"],
            "bbox": item["bbox"],
            "score": item["score"],
            "order": order,
            "text": "\n".join(text_by_layout.get(item["id"], [])),
        }
        for order, item in enumerate(layout_items)
    ]

    width, height = image.size
    full_text = "\n".join(
        region["text"] for region in text_regions if region.get("text", "").strip()
    )
    metadata = document_metadata(full_text, layout, text_regions, mode)
    timings["postprocess"] = _ms(stage)
    timings["total"] = _ms(started)
    return {
        "image": {
            "filename": filename,
            "width": width,
            "height": height,
        },
        "metrics": {
            "timings_ms": timings,
            "layout_blocks": len(layout_items),
            "layout_used": layout_used,
            "detector_calls": 1 if DET_STRATEGY == "page" else len(layout_items),
            "recognition_batch_size": REC_BATCH_SIZE,
            "detection_strategy": DET_STRATEGY,
            "detection_model": DET_MODEL,
            "layout_model": LAYOUT_MODEL if layout_used else None,
            "recognition_decoder": REC_DECODE,
            "1_layout_confidence": _mean_score(layout_items, "score") if layout_used else None,
            "2_text_detection_confidence": _mean_score(detected_lines, "det_score"),
            # VietOCR hiện chỉ trả text
            "3_text_recognition_confidence": None,
            "total_detected_lines": len(detected_lines),
        },
        **metadata,
        "full_text": full_text,
        "layout": layout,
        "text_regions": text_regions,
    }


def warmup_models():
    """Initialize predictors and run a small inference before accepting requests."""
    from PIL import ImageDraw
    from features.td.model import td_detector
    from features.ocr.model import vietocr_detector

    page = Image.new("RGB", (640, 480), "white")
    ImageDraw.Draw(page).text((40, 40), "OpenSight OCR warmup", fill="black")
    array = np.array(page)
    td_detector.predict(array)
    vietocr_detector.predict_batch([page.crop((30, 30, 220, 70))])
    if LAYOUT_POLICY != "never":
        from features.dla.model import get_dla_model
        get_dla_model().predict(array)
