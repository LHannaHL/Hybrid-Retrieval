from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
MODEL = ROOT / 'models' / 'bge-small-zh-v1.5'
MODEL_ID = 'BAAI/bge-small-zh-v1.5'
QUERY_PREFIX = '为这个句子生成表示以用于检索相关文章：'
os.environ.setdefault('HF_HOME', str(ROOT / 'models' / 'hf-cache'))
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
os.environ.setdefault('GRADIO_ANALYTICS_ENABLED', 'False')

HELLO_TOPICS = {
    'chapter_computational_complexity': '复杂度分析',
    'chapter_array_and_linkedlist': '数组与链表',
    'chapter_stack_and_queue': '栈与队列',
    'chapter_hashing': '哈希表',
    'chapter_tree': '树',
    'chapter_heap': '堆',
    'chapter_graph': '图',
    'chapter_searching': '查找',
    'chapter_sorting': '排序',
}
OI_PAGES = {
    'ds/dsu.md': ('并查集', '并查集'),
    'graph/topo.md': ('拓扑排序', '图'),
    'graph/shortest-path.md': ('最短路', '图'),
    'graph/mst.md': ('最小生成树', '图'),
}
