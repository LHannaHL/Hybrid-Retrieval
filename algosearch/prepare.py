import argparse
import hashlib
import json
import time
import numpy as np
from .config import DATA, MODEL
from .importer import import_corpus
from .embeddings import LocalEncoder, download_model


def build_index():
    corpus = DATA / 'corpus.jsonl'
    rows = [json.loads(line) for line in corpus.read_text().splitlines() if line.strip()]
    started = time.perf_counter()
    encoder = LocalEncoder()
    vectors = encoder.encode([r['search_text'] for r in rows], show_progress=True).astype(np.float32)
    if not np.isfinite(vectors).all(): raise ValueError('文献向量包含无效数值。')
    destination = DATA / 'index'
    destination.mkdir(exist_ok=True)
    with (destination / 'embeddings.npy.tmp').open('wb') as f: np.save(f, vectors)
    model = json.loads((MODEL / 'algosearch_model.json').read_text())
    metadata = {'schema': 1, 'corpus_sha256': hashlib.sha256(corpus.read_bytes()).hexdigest(),
                'chunks': len(rows), 'dimensions': vectors.shape[1], 'model': model,
                'embedding_text': 'topic + title + heading + content; max_seq_length=512',
                'elapsed_seconds': round(time.perf_counter() - started, 2)}
    (destination / 'embeddings.npy.tmp').replace(destination / 'embeddings.npy')
    (destination / 'metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    print(json.dumps(metadata, ensure_ascii=False, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description='下载选定资料与模型，生成本地检索索引。')
    parser.add_argument('--offline', action='store_true', help='仅使用已缓存资料与模型重建')
    parser.add_argument('--refresh', action='store_true', help='刷新资料到新的固定提交版本')
    parser.add_argument('--index-only', action='store_true')
    args = parser.parse_args()
    if not args.index_only: import_corpus(args.refresh, args.offline)
    if not (MODEL / 'algosearch_model.json').exists():
        if args.offline: raise FileNotFoundError('尚未下载本地语义模型。')
        download_model()
    build_index()


if __name__ == '__main__': main()
