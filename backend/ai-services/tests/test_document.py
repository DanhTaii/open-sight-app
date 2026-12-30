import unittest

from features.document.services import classify_document, document_metadata, summarize, table_rows


class DocumentTests(unittest.TestCase):
    def test_invoice_precedes_table(self):
        self.assertEqual(classify_document("HÓA ĐƠN\nTổng tiền: 120.000", [{"type": "table"}]), "invoice")

    def test_long_text_and_unknown(self):
        self.assertEqual(classify_document("Nội dung tài liệu. " * 20, []), "long_text")
        self.assertEqual(classify_document("Xin chào", []), "unknown")

    def test_manual_mode_and_invoice_fields(self):
        result = document_metadata("Hóa đơn\nTổng tiền: 120.000", [], [], "invoice")
        self.assertEqual(result["effective_type"], "invoice")
        self.assertEqual(result["invoice_fields"]["total"], "Tổng tiền: 120.000")
        with self.assertRaises(ValueError):
            document_metadata("", [], [], "other")

    def test_summary_uses_source_sentences(self):
        text = "Tài liệu nói về cây xanh. Cây xanh giúp giảm nhiệt. Thành phố cần trồng thêm cây xanh. Mọi người cùng chăm sóc cây."
        summary = summarize(text, max_sentences=2)
        self.assertLessEqual(len(summary.split(". ")), 2)
        self.assertTrue(all(sentence.strip().rstrip(".") in text for sentence in summary.split(". ")))

    def test_table_rows(self):
        layout = [{"id": 2, "type": "table"}]
        regions = [
            {"layout_id": 2, "bbox": [20, 0, 40, 10], "text": "Tên"},
            {"layout_id": 2, "bbox": [0, 0, 15, 10], "text": "Mã"},
            {"layout_id": 2, "bbox": [0, 20, 15, 30], "text": "01"},
        ]
        self.assertEqual(table_rows(layout, regions), [["Mã | Tên", "01"]])


if __name__ == "__main__":
    unittest.main()
