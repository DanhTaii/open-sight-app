import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

from app.services import process_document_pipeline
from features.ocr.services import OCRService
from features.td.services import TextDetectionService
from shared.layout_routing import simple_single_column


class Detector:
    def __init__(self, polygons):
        self.polygons = polygons
        self.calls = 0

    def predict(self, image):
        self.calls += 1
        return {"dt_polys": self.polygons, "dt_scores": [0.9] * len(self.polygons)}


def polygon(x, y, w=80, h=8):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


class PipelinePerformanceTests(unittest.TestCase):
    def test_page_detector_runs_once_and_preserves_unassigned_text(self):
        detector = Detector([polygon(5, 5), polygon(120, 30)])
        service = TextDetectionService(detector)
        image = Image.new("RGB", (240, 100))
        layout = [{"id": 0, "type": "table", "bbox": [0, 0, 100, 20], "score": 1}]
        lines, debug = service.text_detection_handle(np.array(image), image, layout, strategy="page")
        self.assertEqual(detector.calls, 1)
        self.assertIsNone(debug)
        self.assertEqual(len(lines), 2)
        self.assertEqual(len(layout), 2)
        self.assertNotEqual(lines[0]["layout_id"], lines[1]["layout_id"])

    def test_batch_recognition_restores_order(self):
        model = Mock()
        model.predict_batch.side_effect = lambda images: [str(im.width) for im in images]
        service = OCRService(model)
        lines = [{"layout_id": 0, "bbox": [0, 0, w, 8], "poly": [], "det_score": 1}
                 for w in [40, 10, 30]]
        regions, gallery = service.text_recognition_handle(np.zeros((20, 50, 3), dtype=np.uint8), lines)
        self.assertEqual([r["text"] for r in regions], ["40", "10", "30"])
        self.assertEqual(gallery, [])
        self.assertGreaterEqual(model.predict_batch.call_count, 1)

    def test_simple_prose_skips_layout(self):
        detector = Detector([polygon(5, 5 + i * 12) for i in range(6)])
        model = Mock()
        model.predict_batch.side_effect = lambda images: ["Một đoạn văn bản tiếng Việt cần đọc cho người sử dụng."] * len(images)
        layout = Mock()
        with patch("app.services.td_service", TextDetectionService(detector)), \
             patch("app.services.ocr_service", OCRService(model)), \
             patch("app.services.dla_service", layout), \
             patch("app.services.LAYOUT_POLICY", "auto"), patch("app.services.DET_STRATEGY", "page"):
            result = process_document_pipeline(Image.new("RGB", (200, 100)))
        layout.dla_handle.assert_not_called()
        self.assertFalse(result["metrics"]["layout_used"])
        self.assertEqual(detector.calls, 1)
        self.assertIn("recognition", result["metrics"]["timings_ms"])

    def test_table_runs_deferred_layout_and_maps_regions(self):
        detector = Detector([polygon(5, 5), polygon(110, 5)])
        model = Mock()
        model.predict_batch.side_effect = lambda images: ["Tên"] * len(images)
        layout = Mock()
        layout.dla_handle.return_value = ([{"id": 0, "type": "table", "bbox": [0, 0, 200, 50], "score": 1}], None)
        with patch("app.services.td_service", TextDetectionService(detector)), \
             patch("app.services.ocr_service", OCRService(model)), \
             patch("app.services.dla_service", layout), \
             patch("app.services.LAYOUT_POLICY", "auto"), patch("app.services.DET_STRATEGY", "page"):
            result = process_document_pipeline(Image.new("RGB", (200, 100)))
        layout.dla_handle.assert_called_once()
        self.assertTrue(result["metrics"]["layout_used"])
        self.assertEqual(result["doc_type"], "table")
        self.assertEqual(result["table_rows"], [["Tên | Tên"]])

    def test_parallel_columns_not_treated_as_simple(self):
        regions = [{"bbox": [5, i * 12, 80, i * 12 + 8], "text": "a" * 60} for i in range(5)]
        regions.append({"bbox": [110, 12, 180, 20], "text": "b" * 60})
        self.assertFalse(simple_single_column("a" * 300, regions, 200))


if __name__ == "__main__":
    unittest.main()
