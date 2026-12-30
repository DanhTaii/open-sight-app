"""Run from ai-services: python -m scripts.benchmark_ocr path/to/page.png"""
import argparse
import json
from statistics import median
from time import perf_counter

from PIL import Image
from app.services import process_document_pipeline
from features.document.services import SUPPORTED_TYPES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    parser.add_argument("--mode", choices=sorted(SUPPORTED_TYPES), default="auto")
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--compare-decoders", action="store_true",
                        help="Run stock and fast VietOCR decoding once more and compare text")
    args = parser.parse_args()
    if args.warmup < 0 or args.runs < 1:
        parser.error("--warmup must be >= 0 and --runs must be >= 1")
    with Image.open(args.image) as source:
        image = source.convert("RGB")
    samples = []
    for index in range(args.warmup + args.runs):
        started = perf_counter()
        result = process_document_pipeline(image, filename="benchmark", mode=args.mode)
        timings = dict(result["metrics"]["timings_ms"])
        timings["wall"] = round((perf_counter() - started) * 1000, 2)
        print(json.dumps({"run": index + 1, "warmup": index < args.warmup,
                          "timings_ms": timings, "lines": result["metrics"]["total_detected_lines"],
                          "layout_used": result["metrics"]["layout_used"],
                          "text_chars": len(result["full_text"])}, ensure_ascii=False))
        if index >= args.warmup:
            samples.append(timings)
    print(json.dumps({"median_ms": {key: round(median(s[key] for s in samples), 2)
                                    for key in samples[0]}}, ensure_ascii=False))
    if args.compare_decoders:
        from features.ocr import model as ocr_model
        original_decoder = ocr_model.REC_DECODE
        results = {}
        try:
            for decoder in ("stock", "fast"):
                ocr_model.REC_DECODE = decoder
                result = process_document_pipeline(image, filename="benchmark", mode=args.mode)
                results[decoder] = (result["full_text"], result["metrics"]["timings_ms"]["recognition"])
        finally:
            ocr_model.REC_DECODE = original_decoder
        print(json.dumps({"decoder_comparison": {
            "text_identical": results["stock"][0] == results["fast"][0],
            "stock_ms": results["stock"][1], "fast_ms": results["fast"][1],
        }}, ensure_ascii=False))


if __name__ == "__main__":
    main()
