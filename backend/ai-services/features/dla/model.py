from functools import lru_cache

from paddleocr import LayoutDetection
from shared.result_handle import get_result_data
from shared.ocr_config import CPU_THREADS, LAYOUT_MODEL, LAYOUT_MODEL_DIR, PADDLE_DEVICE, PADDLE_MKLDNN

class DLAModel:
    def __init__(self, model_name=LAYOUT_MODEL, model_dir=LAYOUT_MODEL_DIR, device=PADDLE_DEVICE):
        print(f"Loading layout model ({model_name})...")

        options = {
            "model_name": model_name,
            "device": device,
            "enable_mkldnn": PADDLE_MKLDNN,
            "cpu_threads": CPU_THREADS,
        }

        if model_dir is not None:
            options["model_dir"] = str(model_dir)

        self.model = LayoutDetection(**options)
        print("Layout model ready.")

    def predict(self, image_input, threshold=0.1, layout_nms=False):
        """Dự đoán các khối bố cục trên ảnh và trả về dict đã chuẩn hóa."""
        results = self.model.predict(
            image_input,
            batch_size=1,
            threshold=threshold,
            layout_nms=layout_nms,
        )
        if not results:
            return {}
        return get_result_data(results[0])

@lru_cache(maxsize=2)
def get_dla_model(model_name=LAYOUT_MODEL, model_dir=LAYOUT_MODEL_DIR):
    return DLAModel(model_name=model_name, model_dir=model_dir)
