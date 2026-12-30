import unittest
from unittest.mock import patch

from PIL import Image

from app.ocr_pipeline import assemble_ocr_json, process_ocr_pipeline


class RawOCRTests(unittest.TestCase):
    def test_json_groups_lines_and_preserves_orphans(self):
        layout = [{"id": 0, "type": "text", "bbox": [0, 0, 100, 40], "score": 0.9}]
        lines = [{"det_score": 0.8}, {"det_score": 0.6}, {"det_score": 0.7}]
        regions = [
            {"layout_id": 0, "bbox": [0, 20, 80, 30], "text": "Dòng hai", "rec_score": 0.8},
            {"layout_id": 0, "bbox": [0, 5, 80, 15], "text": "Dòng một", "rec_score": 0.9},
            {"layout_id": None, "bbox": [0, 50, 80, 60], "text": "Ngoài khối", "rec_score": 0.7},
        ]
        result = assemble_ocr_json("page.png", (100, 80), layout, lines, regions)
        self.assertEqual(result["layout"][0]["text"], "Dòng một Dòng hai")
        self.assertEqual(result["layout"][1]["text"], "Ngoài khối")
        self.assertEqual(result["metrics"]["3_text_recognition_confidence"], 0.8)
        self.assertIsNone(result["speech_summary"])
        self.assertIsNone(result["doc_type"])

    @patch("app.ocr_pipeline.ocr_service")
    @patch("app.ocr_pipeline.td_service")
    @patch("app.ocr_pipeline.dla_service")
    def test_pipeline_uses_layout_page_detection_and_scored_recognition(self, dla, td, ocr):
        dla.dla_handle.return_value = ([], None)
        td.text_detection_handle.return_value = ([], None)
        ocr.text_recognition_handle.return_value = ([], [])
        result = process_ocr_pipeline(Image.new("RGB", (100, 80)), "page.png")
        self.assertTrue(dla.dla_handle.call_args.kwargs["notebook"])
        self.assertEqual(td.text_detection_handle.call_args.kwargs["strategy"], "page")
        self.assertTrue(ocr.text_recognition_handle.call_args.kwargs["include_scores"])
        self.assertEqual(result["image"]["filename"], "page.png")
