import numpy as np
from PIL import ImageDraw
from shared.ocr_config import RAW_LAYOUT_MODEL, RAW_LAYOUT_MODEL_DIR

# Tập các nhãn bố cục có chứa văn bản cần bóc tách
TEXT_LABELS = {
    "text", "title", "doc_title", "paragraph_title",
    "header", "footer", "table", "list", "abstract",
    "reference", "para", "sec_1", "sec_2", "sec_3", "cap",
    "content", "paragraph", "section_header", "table_caption", "footnote",
    "figure_title", "figure_caption", "number"
}
EXCLUDED_NON_TEXT_LABELS = {"image", "figure", "chart", "formula", "seal"}


def sort_layout_reading_order(items, width, height):
    """Reading order for one- and two-column pages, following the demo notebook."""
    mid_x = width * 0.5
    top_cutoff = height * 0.22
    left = [b for b in items if b["bbox"][1] >= top_cutoff and b["bbox"][2] <= mid_x * 1.08]
    right = [b for b in items if b["bbox"][1] >= top_cutoff and b["bbox"][0] >= mid_x * 0.92]
    two_columns = len(left) >= 2 and len(right) >= 2

    def key(item):
        x1, y1, x2, y2 = item["bbox"]
        if y2 < top_cutoff or x2 - x1 > width * 0.58:
            return (0, y1, x1)
        if two_columns:
            return (1 if (x1 + x2) / 2 < mid_x else 2, y1, x1)
        return (1, y1, x1)

    ordered = sorted(items, key=key)
    for index, item in enumerate(ordered):
        item["id"] = index
    return ordered


class DLAService:
    def __init__(self):
        self.dla_model = None
        self.notebook_model = None

    def dla_handle(self, original, image, debug=False, notebook=False):
        from features.dla.model import get_dla_model
        if notebook:
            if self.notebook_model is None:
                self.notebook_model = get_dla_model(RAW_LAYOUT_MODEL, RAW_LAYOUT_MODEL_DIR)
            model = self.notebook_model
        else:
            if self.dla_model is None:
                self.dla_model = get_dla_model()
            model = self.dla_model
        height, width = original.shape[:2]
        layout_image = image.copy() if debug else None
        draw_layout = ImageDraw.Draw(layout_image) if debug else None

        # Chạy dự đoán bố cục
        layout_data = (model.predict(original, threshold=0.35, layout_nms=True)
                       if notebook else model.predict(original))
        boxes = layout_data.get("boxes", [])

        layout_items = []
        for idx, item in enumerate(boxes):
            label = str(item.get("label", "")).lower()
            score = float(item.get("score", 0.0))
            x1, y1, x2, y2 = item.get("coordinate", [0, 0, 0, 0])

            # Giới hạn tọa độ an toàn trong khung ảnh
            x1 = max(0, int(x1))
            y1 = max(0, int(y1))
            x2 = min(width, int(x2))
            y2 = min(height, int(y2))

            if x2 <= x1 or y2 <= y1:
                continue

            # Chỉ giữ lại các vùng chứa văn bản
            keep = label not in EXCLUDED_NON_TEXT_LABELS if notebook else label in TEXT_LABELS
            if keep:
                layout_items.append({
                    "id": idx,
                    "type": label,
                    "bbox": [x1, y1, x2, y2],
                    "score": score
                })

                # Vẽ khung bố cục màu đỏ lên ảnh minh họa
                if debug:
                    draw_layout.rectangle([x1, y1, x2, y2], outline="red", width=3)
                    draw_layout.text((x1, max(0, y1 - 15)), f"{label} ({score:.2f})", fill="red")

        # Sắp xếp thứ tự đọc của các khối bố cục (trên xuống dưới, trái qua phải)
        if notebook:
            layout_items = sort_layout_reading_order(layout_items, width, height)
        else:
            layout_items.sort(key=lambda item: (item["bbox"][1], item["bbox"][0]))

        # Đánh lại ID theo đúng thứ tự đọc mới
        for new_id, item in enumerate(layout_items):
            item["id"] = new_id

        return layout_items, layout_image

dla_service = DLAService()
