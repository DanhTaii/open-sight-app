from PIL import Image

from shared.ocr_config import REC_BATCH_SIZE


class OCRService:
    def __init__(self, model=None):
        self.model = model

    def text_recognition_handle(self, original, detected_lines, debug=False, include_scores=False, padding=0):
        if not detected_lines:
            return [], []
        if self.model is None:
            from features.ocr.model import vietocr_detector
            self.model = vietocr_detector
        height, width = original.shape[:2]
        regions = []
        for index, line in enumerate(detected_lines):
            x1, y1, x2, y2 = line["bbox"]
            bbox = [max(0, int(x1)), max(0, int(y1)), min(width, int(x2)), min(height, int(y2))]
            if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                continue
            regions.append({
                "id": index, "layout_id": line["layout_id"], "poly": line["poly"],
                "bbox": bbox, "det_score": line["det_score"], "text": "",
            })

        # Similar aspect ratios tend to have the same resized width in VietOCR's
        # internal buckets. Restore original reading order after batched inference.
        indices = sorted(range(len(regions)), key=lambda i:
                         (regions[i]["bbox"][2] - regions[i]["bbox"][0]) /
                         (regions[i]["bbox"][3] - regions[i]["bbox"][1]))
        gallery = []
        for start in range(0, len(indices), REC_BATCH_SIZE):
            batch_indices = indices[start:start + REC_BATCH_SIZE]
            images = []
            for i in batch_indices:
                x1, y1, x2, y2 = regions[i]["bbox"]
                images.append(Image.fromarray(original[max(0, y1-padding):min(height, y2+padding),
                                                       max(0, x1-padding):min(width, x2+padding)]))
            if include_scores:
                texts, scores = self.model.predict_batch(images, return_scores=True)
                if len(scores) != len(images):
                    raise RuntimeError("VietOCR returned an unexpected score count")
            else:
                texts = self.model.predict_batch(images)
            if len(texts) != len(images):
                raise RuntimeError("VietOCR returned an unexpected batch size")
            for position, (i, image, text) in enumerate(zip(batch_indices, images, texts)):
                regions[i]["text"] = text.strip()
                if include_scores:
                    regions[i]["rec_score"] = round(float(scores[position]), 4)
                if debug:
                    gallery.append((image, f"Line {regions[i]['id'] + 1}: {text}"))
        return regions, gallery


ocr_service = OCRService()
