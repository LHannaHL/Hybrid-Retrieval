"""Exact CPU retrieval with explicit Min-Max CC, filters, and article deduplication."""
from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import threading
import time
import numpy as np
from rank_bm25 import BM25Okapi
from .config import DATA
from .embeddings import LocalEncoder
from .tokenization import tokenize


def minmax(scores):
    values = np.asarray(scores, dtype=np.float64)
    if not values.size: return values.copy()
    if not np.isfinite(values).all(): raise ValueError('检索分数包含无效数值。')
    delta = values.max() - values.min()
    if delta < 1e-12: return np.zeros_like(values)
    return (values - values.min()) / delta


def convex_combination(sparse, dense, alpha):
    if not np.isfinite(alpha) or not 0 <= alpha <= 1:
        raise ValueError('语义权重必须介于 0 和 1 之间。')
    if np.shape(sparse) != np.shape(dense): raise ValueError('两路分数长度不同。')
    lexical, semantic = minmax(sparse), minmax(dense)
    return (1 - alpha) * lexical + alpha * semantic, lexical, semantic


@dataclass
class SearchResponse:
    results: list
    elapsed_ms: float
    encoding_ms: float
    eligible_chunks: int
    eligible_articles: int
    query_cached: bool
    keyword_match: bool


class SearchEngine:
    def __init__(self, documents, vectors, encoder=None):
        self.documents = documents
        self.vectors = np.asarray(vectors, dtype=np.float32)
        if not documents or self.vectors.ndim != 2 or len(documents) != len(self.vectors):
            raise ValueError('资料与向量索引不一致，请重新建立索引。')
        if not np.isfinite(self.vectors).all(): raise ValueError('文献向量无效。')
        norms = np.linalg.norm(self.vectors, axis=1, keepdims=True)
        if (norms < 1e-12).any(): raise ValueError('存在零向量，需重新生成文献向量。')
        self.vectors = self.vectors / norms
        self.encoder = encoder if encoder is not None else LocalEncoder()
        self.bm25 = BM25Okapi([tokenize(d['search_text']) or ['_empty_'] for d in documents])
        self.query_cache, self.lock = OrderedDict(), threading.Lock()
        self.sources = sorted({d['source'] for d in documents})
        self.topics = sorted({d['topic'] for d in documents})
        self.article_count = len({d['article_id'] for d in documents})

    @classmethod
    def load(cls, folder=DATA):
        folder = Path(folder)
        try:
            content = (folder / 'corpus.jsonl').read_bytes()
            metadata = json.loads((folder / 'index/metadata.json').read_text())
            vectors = np.load(folder / 'index/embeddings.npy', allow_pickle=False)
        except FileNotFoundError as exc:
            raise FileNotFoundError('资料或向量尚未就绪，请先运行 .venv/bin/python -m algosearch.prepare。') from exc
        if hashlib.sha256(content).hexdigest() != metadata.get('corpus_sha256'):
            raise ValueError('资料已更新，向量索引已过期。请运行 .venv/bin/python -m algosearch.prepare --index-only。')
        docs = [json.loads(line) for line in content.decode('utf-8').splitlines() if line.strip()]
        if vectors.shape != (len(docs), metadata['dimensions']): raise ValueError('向量维度与索引记录不一致。')
        return cls(docs, vectors)

    def _query_vector(self, query):
        with self.lock:
            if query in self.query_cache:
                vector = self.query_cache.pop(query)
                self.query_cache[query] = vector
                return vector, True
        vector = np.asarray(self.encoder.encode([query], query=True)[0], dtype=np.float32)
        norm = np.linalg.norm(vector)
        if vector.shape != (self.vectors.shape[1],) or not np.isfinite(vector).all() or norm < 1e-12:
            raise ValueError('查询向量无效或与本地索引维度不匹配。')
        vector /= norm
        with self.lock:
            self.query_cache[query] = vector
            if len(self.query_cache) > 128: self.query_cache.popitem(last=False)
        return vector, False

    def search(self, query, sources=None, topics=None, top_k=10, alpha=0.5, method='cc'):
        started = time.perf_counter()
        query = query.strip()
        if not query: raise ValueError('请输入要查找的术语或需求描述。')
        if len(query) > 500: raise ValueError('查询请控制在 500 个字符以内。')
        if method not in {'cc', 'bm25', 'dense'}: raise ValueError('不支持的检索方法。')
        if not np.isfinite(alpha) or not 0 <= alpha <= 1: raise ValueError('语义权重必须介于 0 和 1 之间。')
        top_k = int(top_k)
        if not 1 <= top_k <= 20: raise ValueError('结果数必须介于 1 和 20 之间。')
        sources, topics = set(sources or []), set(topics or [])
        eligible = np.array([i for i, d in enumerate(self.documents)
                             if (not sources or d['source'] in sources) and
                             (not topics or d['topic'] in topics)], dtype=np.int64)
        articles = len({self.documents[i]['article_id'] for i in eligible})
        if not len(eligible): return SearchResponse([], (time.perf_counter()-started)*1000, 0, 0, 0, False, False)
        lexical = self.bm25.get_scores(tokenize(query))[eligible]
        encode_start = time.perf_counter()
        if method == 'bm25' or (method == 'cc' and alpha == 0):
            semantic, cached = np.zeros(len(eligible)), False
            encoding_ms = 0
        else:
            vector, cached = self._query_vector(query)
            encoding_ms = (time.perf_counter() - encode_start) * 1000
            # Small corpus: deterministic float32 dot products without BLAS dispatch.
            semantic = np.einsum('ij,j->i', self.vectors[eligible], vector, optimize=False)
        final, norm_sparse, norm_dense = convex_combination(lexical, semantic, alpha)
        if method == 'bm25': final = norm_sparse
        if method == 'dense': final = norm_dense
        order = sorted(range(len(eligible)), key=lambda j: (-float(final[j]), self.documents[eligible[j]]['chunk_id']))
        results, seen = [], set()
        for j in order:
            doc = self.documents[eligible[j]]
            if doc['article_id'] in seen: continue
            if (method == 'bm25' or (method == 'cc' and alpha == 0)) and lexical[j] <= 0: continue
            seen.add(doc['article_id'])
            results.append({**doc, 'rank': len(results)+1, 'score': float(final[j]),
                            'bm25_score': float(lexical[j]), 'dense_score': float(semantic[j]),
                            'bm25_normalized': float(norm_sparse[j]), 'dense_normalized': float(norm_dense[j])})
            if len(results) >= top_k: break
        return SearchResponse(results, (time.perf_counter()-started)*1000, encoding_ms,
                              len(eligible), articles, cached, bool((lexical > 0).any()))
