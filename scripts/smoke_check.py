"""Offline integration checks against the downloaded corpus and actual local model.
These hand-picked acceptance cases are not a retrieval benchmark.
"""
import json
import os
from pathlib import Path
import sys
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algosearch.config import ROOT
from algosearch.search import SearchEngine

CASES = [
    ('AVL 树旋转', 'avl_tree.md'),
    ('合并集合并判断是否同组', 'dsu.md'),
    ('安排存在先后依赖的任务', 'topo.md'),
    ('快速排序的时间复杂度', 'quick_sort.md'),
    ('Dijkstra 负权边', 'shortest-path.md'),
    ('先进先出 FIFO 队列', 'queue.md'),
    ('哈希冲突', 'hash_collision.md'),
    ('链表插入删除', 'linked_list.md'),
    ('找出最大的k个元素', 'top_k.md'),
    ('有序数组二分查找', 'binary_search.md'),
]


def main():
    engine = SearchEngine.load()
    records = []
    for query, target in CASES:
        response = engine.search(query, top_k=5)
        paths = [Path(row['path']).name for row in response.results]
        rank = paths.index(target) + 1 if target in paths else None
        records.append({'query': query, 'expected_article': target, 'rank': rank,
                        'elapsed_ms': round(response.elapsed_ms, 2)})
        assert rank is not None, f'{query}: {target} 不在前 5 篇，实际为 {paths}'
        print(f'通过：{query} → {target}，第 {rank} 位', flush=True)
    filtered = engine.search('拓扑排序', sources=['OI Wiki'], topics=['图'], top_k=20)
    assert filtered.results and all(r['source'] == 'OI Wiki' and r['topic'] == '图' for r in filtered.results)
    assert engine.search('AVL 树', sources=['OI Wiki'], topics=['树']).results == []
    assert engine.search('AVL 树旋转').query_cached
    assert all(r['bm25_score'] > 0 for r in engine.search('AVL', alpha=0).results)
    assert engine.search('有序数组查找', alpha=1).results
    output = ROOT / 'logs/smoke_check.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({'offline': True, 'cases': records, 'filter_checks': 'passed'}, ensure_ascii=False, indent=2))
    print('通过：来源与主题筛选、无交集、查询缓存、CC 两端权重。')


if __name__ == '__main__': main()
