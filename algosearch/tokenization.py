import logging
import re
import threading
import jieba
from .config import DATA

TERMS = '''数据结构 算法 并查集 路径压缩 按秩合并 拓扑排序 最短路 最短路径 最小生成树
二叉树 二叉搜索树 平衡二叉树 红黑树 左旋 右旋 二分查找 快速排序 归并排序 堆排序
插入排序 选择排序 冒泡排序 计数排序 基数排序 桶排序 哈希表 哈希冲突 散列表 链表
双向链表 栈 队列 双向队列 优先队列 时间复杂度 空间复杂度 邻接表 邻接矩阵
深度优先搜索 广度优先搜索 深度优先遍历 广度优先遍历 动态规划 分治 递归 贪心
连通分量 强连通分量 有向无环图 负权边 负环 二分图 循环数组'''.split()
STOP = set('的 了 和 与 是 在 将 为 一个 一种 如何 什么 怎么 哪些 以及 可以 进行 使用 通过 我 想 要 请 请问 这个 那个 是否 有 吗 呢 及 中 对 于 或'.split())
_tokenizer, _lock = None, threading.Lock()


def tokenize(text: str) -> list[str]:
    global _tokenizer
    if _tokenizer is None:
        with _lock:
            if _tokenizer is None:
                DATA.mkdir(exist_ok=True)
                jieba.setLogLevel(logging.WARNING)
                tokenizer = jieba.Tokenizer()
                tokenizer.tmp_dir = str(DATA)
                tokenizer.cache_file = 'jieba.cache'
                tokenizer.initialize()
                for word in TERMS: tokenizer.add_word(word, freq=100000)
                _tokenizer = tokenizer
    tokens = []
    for segment in re.findall(r'[\u4e00-\u9fff]+|[A-Za-z_][A-Za-z0-9_+#.\-]*|\d+', text.lower()):
        words = _tokenizer.lcut(segment) if re.search(r'[\u4e00-\u9fff]', segment) else [segment]
        tokens.extend(w for w in words if w.strip() and w not in STOP)
    return tokens
