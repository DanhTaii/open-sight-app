import os
import math
from collections import defaultdict

import torch
from vietocr.tool.config import Cfg
from vietocr.tool.predictor import Predictor
from vietocr.tool.translate import process_input

from shared.ocr_config import CPU_THREADS, REC_DECODE


class VietOCRModel:
    def __init__(self):
        torch.set_num_threads(CPU_THREADS)
        config_path = os.getenv("VIETOCR_CONFIG_PATH")
        config = (Cfg.load_config_from_file(config_path) if config_path
                  else Cfg.load_config_from_name("vgg_transformer"))
        weights = os.getenv("VIETOCR_WEIGHTS")
        if weights:
            config["weights"] = weights
        config["cnn"]["pretrained"] = False
        device = os.getenv("VIETOCR_DEVICE", "auto")
        if device == "auto":
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        config["device"] = device
        config["predictor"]["beamsearch"] = False
        self.predictor = Predictor(config)
        self.predictor.model.eval()
        print(f"VietOCR ready on {device}; CPU threads={CPU_THREADS}")

    @torch.inference_mode()
    def predict(self, image):
        return self.predictor.predict(image)

    @torch.inference_mode()
    def predict_batch(self, images, return_scores=False):
        if not images:
            return ([], []) if return_scores else []
        if REC_DECODE == "stock" or self.predictor.config.get("seq_modeling") != "transformer":
            if not return_scores:
                return self.predictor.predict_batch(images)
            texts, scores = self.predictor.predict_batch(images, return_prob=True)
            return texts, [float(s) if math.isfinite(float(s)) else 0.0 for s in scores]

        config = self.predictor.config["dataset"]
        buckets = defaultdict(list)
        for index, image in enumerate(images):
            tensor = process_input(image, config["image_height"], config["image_min_width"], config["image_max_width"])
            buckets[tensor.shape[-1]].append((index, tensor))
        results = [""] * len(images)
        scores = [0.0] * len(images)
        model = self.predictor.model
        vocab = self.predictor.vocab
        for bucket in buckets.values():
            batch = torch.cat([tensor for _, tensor in bucket], dim=0).to(self.predictor.device)
            memory = model.transformer.forward_encoder(model.cnn(batch))
            tokens = torch.full((1, len(bucket)), vocab.go, dtype=torch.long, device=batch.device)
            finished = torch.zeros(len(bucket), dtype=torch.bool, device=batch.device)
            if return_scores:
                prob_sum = torch.zeros(len(bucket), device=batch.device)
                char_count = torch.zeros(len(bucket), device=batch.device)
            # Greedy decoding only needs the highest logit at the last position.
            # Avoid moving full softmax outputs to CPU for each generated character.
            for _ in range(129):
                logits, memory = model.transformer.forward_decoder(tokens, memory)
                last_logits = logits[:, -1, :]
                if return_scores:
                    max_logit, next_token = last_logits.max(dim=-1)
                    valid = ~finished & next_token.gt(3)
                    probability = (max_logit - torch.logsumexp(last_logits, dim=-1)).exp()
                    prob_sum += probability * valid
                    char_count += valid
                else:
                    next_token = last_logits.argmax(dim=-1)
                tokens = torch.cat((tokens, next_token.unsqueeze(0)), dim=0)
                finished |= next_token.eq(vocab.eos)
                if finished.all().item():
                    break
            decoded = vocab.batch_decode(tokens.transpose(0, 1).cpu().tolist())
            batch_scores = (prob_sum / char_count.clamp_min(1)).cpu().tolist() if return_scores else None
            for position, ((index, _), text) in enumerate(zip(bucket, decoded)):
                results[index] = text
                if return_scores:
                    scores[index] = float(batch_scores[position])
        return (results, scores) if return_scores else results


vietocr_detector = VietOCRModel()
