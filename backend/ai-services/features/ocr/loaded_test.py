from pathlib import Path
import torch

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR
    / "models_weight"
    / "ocr"
    / "viet_ocr"
    / "weights"
    / "mcocr_vietocr.pth"
)

print("Model path:", MODEL_PATH)
print("File exists:", MODEL_PATH.exists())

checkpoint = torch.load(
    MODEL_PATH,
    map_location="cpu",
    weights_only=False
)

print(type(checkpoint))

if isinstance(checkpoint, dict):
    print(checkpoint.keys())