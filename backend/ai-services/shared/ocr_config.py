"""Runtime settings for OCR. Set environment variables before starting the server."""
import os
from pathlib import Path


def positive_int(name, default):
    value = int(os.getenv(name, str(default)))
    if value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


CPU_THREADS = positive_int("OCR_CPU_THREADS", min(4, os.cpu_count() or 1))
PADDLE_DEVICE = os.getenv("OCR_PADDLE_DEVICE", "cpu")
PADDLE_MKLDNN = os.getenv("OCR_PADDLE_MKLDNN", "0") == "1" and PADDLE_DEVICE == "cpu"
DET_MODEL = os.getenv("OCR_DET_MODEL", "PP-OCRv5_mobile_det")
_bundled_detector = Path(__file__).resolve().parents[1] / "models_weight" / "paddle" / DET_MODEL
DET_MODEL_DIR = os.getenv("OCR_DET_MODEL_DIR") or (
    str(_bundled_detector) if (_bundled_detector / "inference.pdiparams").is_file() else None
)
LAYOUT_MODEL = os.getenv("OCR_LAYOUT_MODEL", "PP-DocLayout-M")
_bundled_layout = Path(__file__).resolve().parents[1] / "models_weight" / "paddle" / LAYOUT_MODEL
LAYOUT_MODEL_DIR = os.getenv("OCR_LAYOUT_MODEL_DIR") or (
    str(_bundled_layout) if (_bundled_layout / "inference.pdiparams").is_file() else None
)
RAW_LAYOUT_MODEL = os.getenv("OCR_RAW_LAYOUT_MODEL", "PP-DocLayoutV2")
_raw_layout = Path(__file__).resolve().parents[1] / "models_weight" / "paddle" / RAW_LAYOUT_MODEL
RAW_LAYOUT_MODEL_DIR = os.getenv("OCR_RAW_LAYOUT_MODEL_DIR") or (
    str(_raw_layout) if (_raw_layout / "inference.pdiparams").is_file() else None
)
DET_MAX_SIDE = positive_int("OCR_DET_MAX_SIDE", 1280)
REC_BATCH_SIZE = positive_int("OCR_REC_BATCH_SIZE", 8)
REC_DECODE = os.getenv("VIETOCR_DECODE", "fast")
if REC_DECODE not in {"fast", "stock"}:
    raise ValueError("VIETOCR_DECODE must be 'fast' or 'stock'")
DET_STRATEGY = os.getenv("OCR_DET_STRATEGY", "page")
if DET_STRATEGY not in {"page", "layout"}:
    raise ValueError("OCR_DET_STRATEGY must be 'page' or 'layout'")
LAYOUT_POLICY = os.getenv("OCR_LAYOUT_POLICY", "auto")
if LAYOUT_POLICY not in {"auto", "always", "never"}:
    raise ValueError("OCR_LAYOUT_POLICY must be 'auto', 'always' or 'never'")
