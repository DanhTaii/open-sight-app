from io import BytesIO
from contextlib import asynccontextmanager
import json
import os

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool
from features.document.services import SUPPORTED_TYPES

@asynccontextmanager
async def lifespan(app):
    if os.getenv("OCR_WARMUP", "0") == "1":
        from app.services import warmup_models
        await run_in_threadpool(warmup_models)
    yield


app = FastAPI(lifespan=lifespan)

def _run_document_pipeline(image: Image.Image, filename: str, mode: str):
    from app.services import process_document_pipeline

    return process_document_pipeline(image, filename=filename, mode=mode)


def _run_ocr_pipeline(image: Image.Image, filename: str):
    from app.ocr_pipeline import process_ocr_pipeline

    return process_ocr_pipeline(image, filename=filename)


def _run_ocr_text_pipeline(image: Image.Image, filename: str):
    from app.ocr_pipeline import process_ocr_pipeline

    return process_ocr_pipeline(image, filename=filename, text_only=True)


def _print_ocr_result(result):
    try:
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    except UnicodeEncodeError:
        print(json.dumps(result, ensure_ascii=True, indent=2), flush=True)


async def _read_image(file: UploadFile):
    contents = await file.read()
    try:
        image = Image.open(BytesIO(contents))
        image.load()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="File upload không phải ảnh hợp lệ.",
        ) from exc
    return image


@app.post("/ocr")
async def ocr_image(file: UploadFile = File(...)):
    image = await _read_image(file)
    result = await run_in_threadpool(_run_ocr_pipeline, image, file.filename or "uploaded_image")
    _print_ocr_result(result)
    return result


@app.post("/ocr/text")
async def ocr_text(file: UploadFile = File(...)):
    image = await _read_image(file)
    result = await run_in_threadpool(_run_ocr_text_pipeline, image, file.filename or "uploaded_image")
    return {"full_text": result["full_text"]}


@app.post("/analyze")
async def analyze_image(file: UploadFile = File(...), mode: str = Form("auto")):
    if mode not in SUPPORTED_TYPES:
        raise HTTPException(status_code=400, detail="Chế độ tài liệu không hợp lệ.")
    image = await _read_image(file)

    filename = file.filename or "uploaded_image"
    return await run_in_threadpool(_run_document_pipeline, image, filename, mode)
