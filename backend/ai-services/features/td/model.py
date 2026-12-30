from paddleocr import TextDetection
from shared.result_handle import get_result_data
from shared.ocr_config import CPU_THREADS, DET_MAX_SIDE, DET_MODEL, DET_MODEL_DIR, PADDLE_DEVICE, PADDLE_MKLDNN

class PaddleTextDetectionModel:
    def __init__(self, model_name=DET_MODEL, model_dir=DET_MODEL_DIR, device=PADDLE_DEVICE):
        print(f"Loading text detection model ({model_name})...")

        options = {
            "model_name": model_name,
            "device": device,
            "enable_mkldnn": PADDLE_MKLDNN,
            "cpu_threads": CPU_THREADS,
            "limit_side_len": DET_MAX_SIDE,
            "limit_type": "max",
        }

        if model_dir is not None:
            options["model_dir"] = str(model_dir)

        self.model = TextDetection(**options)
        print("Text detection model ready.")

    def predict(self, image_input):
        """Dự đoán tọa độ các dòng chữ trên ảnh cắt từ DLA."""
        results = self.model.predict(image_input, batch_size=1)

        if not results:
            return {}

        return get_result_data(results[0])

td_detector = PaddleTextDetectionModel()
