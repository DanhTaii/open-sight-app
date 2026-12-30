from vietocr.tool.predictor import Predictor
from vietocr.tool.config import Cfg
from pathlib import Path
import torch

class VietOCRModel:
    def __init__(self):
        print("Đang khởi tạo mô hình VietOCR...")
        #
        # # 1. Xác định đường dẫn gốc ai-services
        # BASE_DIR = Path(__file__).resolve().parents[2]
        #
        # # 2. Đường dẫn đến trọng số đã fine-tune
        # WEIGHT_PATH = (
        #     BASE_DIR
        #     / "models_weight"
        #     / "ocr"
        #     / "viet_ocr"
        #     / "weights"
        #     / "mcocr_vietocr.pth"
        # )
        #
        # if not WEIGHT_PATH.exists():
        #     raise FileNotFoundError(
        #         f"Không tìm thấy trọng số VietOCR: {WEIGHT_PATH}"
        #     )

        config = Cfg.load_config_from_name('vgg_transformer')

        # config["weights"] = str(WEIGHT_PATH)
        
        config['cnn']['pretrained'] = False

        # Tự động nhận diện GPU nếu có, không thì chạy CPU
        config['device'] = 'cuda:0' if torch.cuda.is_available() else 'cpu'
        config['predictor']['beamsearch'] = False

        self.predictor = Predictor(config)
        print(f"Khởi tạo VietOCR thành công trên {config['device']}!")

    def predict(self, pil_image) -> str:
        return self.predictor.predict(pil_image)
    #
    # def predict_batch(self, images: list[Image.Image]) -> list[str]:
    #     """
    #     Nhận diện nhiều ảnh.
    #     """
    #     if not images:
    #         return []
    #
    #     return self.predictor.predict_batch(images)

# Khởi tạo singleton instance duy nhất để dùng chung cho toàn bộ service
vietocr_detector = VietOCRModel()