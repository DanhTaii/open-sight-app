from threading import Lock

# Paddle and VietOCR predictors are shared within one process.
inference_lock = Lock()
