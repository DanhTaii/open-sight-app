from statistics import median

from features.document.services import classify_document
from features.td.services import attach_unassigned, best_layout


def simple_single_column(text, regions, width):
    """Conservative shortcut for long, left-aligned text. Tables can still resemble prose."""
    if len(regions) < 5 or classify_document(text, []) != "long_text":
        return False
    boxes = [region["bbox"] for region in regions if region["text"].strip()]
    if len(boxes) < 5:
        return False
    left = median(box[0] for box in boxes)
    if sum(abs(box[0] - left) <= width * 0.06 for box in boxes) < len(boxes) * 0.8:
        return False
    boxes.sort(key=lambda b: b[1])
    for a, b in zip(boxes, boxes[1:]):
        overlap_y = min(a[3], b[3]) - max(a[1], b[1])
        gap_x = max(b[0] - a[2], a[0] - b[2])
        if overlap_y > 0.5 * min(a[3] - a[1], b[3] - b[1]) and gap_x > width * 0.04:
            return False
    return True


def assign_recognized_layout(lines, regions, layout_items):
    for line in lines:
        line["layout_id"] = best_layout(line["bbox"], layout_items)
    attach_unassigned(lines, layout_items)
    # OCR region IDs refer to indices in the original detection list.
    for region in regions:
        region["layout_id"] = lines[region["id"]]["layout_id"]
    regions.sort(key=lambda r: (r["layout_id"], r["bbox"][1], r["bbox"][0]))
