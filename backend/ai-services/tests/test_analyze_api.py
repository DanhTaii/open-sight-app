import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from app.main import app


class AnalyzeApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        buffer = io.BytesIO()
        Image.new("RGB", (32, 32), "white").save(buffer, format="PNG")
        self.image = buffer.getvalue()

    @patch("app.main._run_document_pipeline")
    def test_mode_passed_to_pipeline(self, pipeline):
        pipeline.return_value = {"effective_type": "table", "full_text": "A"}
        response = self.client.post("/analyze", files={"file": ("page.png", self.image, "image/png")},
                                    data={"mode": "table"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["effective_type"], "table")
        self.assertEqual(pipeline.call_args.args[2], "table")

    def test_rejects_invalid_mode(self):
        response = self.client.post("/analyze", files={"file": ("page.png", self.image, "image/png")},
                                    data={"mode": "other"})
        self.assertEqual(response.status_code, 400)

    def test_rejects_non_image(self):
        response = self.client.post("/analyze", files={"file": ("page.txt", b"text", "text/plain")})
        self.assertEqual(response.status_code, 400)

    @patch("app.main._run_ocr_text_pipeline")
    def test_ocr_text_returns_only_full_text(self, pipeline):
        pipeline.return_value = {"full_text": "Văn bản", "layout": [], "metrics": {}}
        response = self.client.post("/ocr/text", files={"file": ("page.png", self.image, "image/png")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"full_text": "Văn bản"})

    @patch("app.main._run_ocr_pipeline")
    def test_ocr_returns_and_prints_complete_json(self, pipeline):
        expected = {"image": {"filename": "page.png"}, "full_text": "Văn bản", "layout": []}
        pipeline.return_value = expected
        output = io.StringIO()
        with redirect_stdout(output):
            response = self.client.post("/ocr", files={"file": ("page.png", self.image, "image/png")})
        self.assertEqual(response.json(), expected)
        self.assertEqual(json.loads(output.getvalue()), expected)

    @patch.dict(os.environ, {"OCR_WARMUP": "1"})
    @patch("app.services.warmup_models")
    def test_optional_startup_warmup(self, warmup):
        with TestClient(app):
            warmup.assert_called_once()


if __name__ == "__main__":
    unittest.main()
