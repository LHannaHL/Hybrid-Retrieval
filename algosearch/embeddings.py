import json
import os
import threading
from .config import MODEL, MODEL_ID, QUERY_PREFIX, ROOT


def download_model() -> dict:
    os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
    from huggingface_hub import HfApi, snapshot_download
    MODEL.mkdir(parents=True, exist_ok=True)
    info = HfApi().model_info(MODEL_ID)
    names = {f.rfilename for f in info.siblings}
    weight = 'model.safetensors' if 'model.safetensors' in names else 'pytorch_model.bin'
    patterns = [weight, 'config.json', 'modules.json', 'config_sentence_transformers.json',
                'sentence_bert_config.json', '1_Pooling/config.json', 'tokenizer.json',
                'tokenizer_config.json', 'special_tokens_map.json', 'vocab.txt', 'README.md']
    snapshot_download(MODEL_ID, revision=info.sha, local_dir=str(MODEL),
                      allow_patterns=patterns, max_workers=3)
    result = {'model_id': MODEL_ID, 'revision': info.sha, 'query_prefix': QUERY_PREFIX}
    (MODEL / 'algosearch_model.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    return result


class LocalEncoder:
    def __init__(self):
        self.model, self.lock = None, threading.Lock()

    def _load(self):
        if self.model is None:
            if not (MODEL / 'modules.json').exists():
                raise FileNotFoundError('本地语义模型尚未准备，请运行 .venv/bin/python -m algosearch.prepare。')
            import torch
            from sentence_transformers import SentenceTransformer
            torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
            self.model = SentenceTransformer(str(MODEL), device='cpu', local_files_only=True)
            self.model.max_seq_length = 512

    def encode(self, texts, query=False, show_progress=False):
        with self.lock:
            self._load()
            inputs = [QUERY_PREFIX + t for t in texts] if query else texts
            return self.model.encode(inputs, batch_size=16, show_progress_bar=show_progress,
                                     normalize_embeddings=True, convert_to_numpy=True)
