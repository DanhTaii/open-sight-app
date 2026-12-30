import numpy as np
from PIL import ImageDraw

from shared.ocr_config import DET_STRATEGY


def best_layout(bbox, layouts):
    """Choose the block covering most of the line, using smaller blocks to break ties."""
    x1, y1, x2, y2 = bbox
    best_id, best_key = None, (0, 0)
    for block in layouts:
        a, b, c, d = block["bbox"]
        overlap = max(0, min(x2, c) - max(x1, a)) * max(0, min(y2, d) - max(y1, b))
        key = (overlap, -((c - a) * (d - b)))
        if overlap and key > best_key:
            best_id, best_key = block["id"], key
    return best_id


def center_layout(bbox, layouts, margin=6):
    x1, y1, x2, y2 = bbox
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    for block in layouts:
        a, b, c, d = block["bbox"]
        if a - margin <= cx <= c + margin and b - margin <= cy <= d + margin:
            return block["id"]
    return None


def attach_unassigned(lines, layouts):
    """Preserve text outside layout boxes, including when layout detection finds nothing."""
    missing = [line for line in lines if line["layout_id"] is None]
    if missing:
        boxes = [line["bbox"] for line in missing]
        new_id = max((block["id"] for block in layouts), default=-1) + 1
        layouts.append({
            "id": new_id, "type": "text", "score": 0.0,
            "bbox": [min(b[0] for b in boxes), min(b[1] for b in boxes),
                     max(b[2] for b in boxes), max(b[3] for b in boxes)],
        })
        for line in missing:
            line["layout_id"] = new_id
    layouts.sort(key=lambda block: (block["bbox"][1], block["bbox"][0]))
    remap = {block["id"]: i for i, block in enumerate(layouts)}
    for block in layouts:
        block["id"] = remap[block["id"]]
    for line in lines:
        line["layout_id"] = remap[line["layout_id"]]


class TextDetectionService:
    def __init__(self, detector=None):
        self.td_model = detector

    def text_detection_handle(self, original, image, layout_items, strategy=DET_STRATEGY,
                              debug=False, notebook=False):
        if self.td_model is None:
            from features.td.model import td_detector
            self.td_model = td_detector
        height, width = original.shape[:2]
        lines = []
        if strategy == "page":
            crops = [(original, 0, 0, None)]
        elif strategy == "layout":
            crops = [(original[y1:y2, x1:x2], x1, y1, block["id"])
                     for block in layout_items for x1, y1, x2, y2 in [block["bbox"]]]
        else:
            raise ValueError("Unknown detection strategy")

        for crop, x1, y1, layout_id in crops:
            if not crop.size:
                continue
            data = self.td_model.predict(crop)
            scores = data.get("dt_scores", [])
            for index, polygon in enumerate(data.get("dt_polys", [])):
                poly = np.array(polygon, dtype=np.float32, copy=True)
                poly[:, 0] += x1
                poly[:, 1] += y1
                bbox = [max(0, int(poly[:, 0].min())), max(0, int(poly[:, 1].min())),
                        min(width, int(poly[:, 0].max())), min(height, int(poly[:, 1].max()))]
                if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                    continue
                lines.append({
                    "layout_id": layout_id if layout_id is not None else (
                        center_layout(bbox, layout_items) if notebook else best_layout(bbox, layout_items)),
                    "poly": poly.astype(int).tolist(), "bbox": bbox,
                    "det_score": float(scores[index]) if index < len(scores) else 0.0,
                })
        if notebook:
            lines.sort(key=lambda line: (line["layout_id"] is None,
                                         line["layout_id"] if line["layout_id"] is not None else 0,
                                         line["bbox"][1], line["bbox"][0]))
        else:
            attach_unassigned(lines, layout_items)
            lines.sort(key=lambda line: (line["layout_id"], line["bbox"][1], line["bbox"][0]))
        debug_image = None
        if debug:
            debug_image = image.copy()
            draw = ImageDraw.Draw(debug_image)
            for line in lines:
                draw.polygon([tuple(p) for p in line["poly"]], outline="lime", width=3)
        return lines, debug_image


td_service = TextDetectionService()
