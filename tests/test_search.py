import json
import hashlib
import numpy as np
import pytest
from algosearch.search import SearchEngine, minmax, convex_combination
from algosearch.tokenization import tokenize
from algosearch.presentation import highlight, render_results


class FakeEncoder:
    def __init__(self): self.calls = 0
    def encode(self, texts, **kwargs):
        self.calls += 1
        return np.array([[1.,0.] for _ in texts])


def engine():
    rows = [
        {'chunk_id':'a1','article_id':'a','source':'Hello 算法','topic':'树','title':'AVL 树','heading':'旋转','content':'AVL 树通过左旋和右旋维护平衡。'*5,'search_text':'AVL 树 旋转 左旋 右旋','url':'https://www.hello-algo.com/chapter_tree/avl_tree/'},
        {'chunk_id':'a2','article_id':'a','source':'Hello 算法','topic':'树','title':'AVL 树','heading':'高度','content':'AVL 树节点具有高度。'*5,'search_text':'AVL 树 高度 平衡','url':'https://www.hello-algo.com/chapter_tree/avl_tree/'},
        {'chunk_id':'b1','article_id':'b','source':'OI Wiki','topic':'图','title':'拓扑排序','heading':'依赖','content':'拓扑排序安排存在先后依赖的任务。'*5,'search_text':'拓扑排序 依赖 有向无环图','url':'https://oi-wiki.org/graph/topo/'},
    ]
    return SearchEngine(rows,np.array([[1.,0.],[.9,.1],[0.,1.]]),FakeEncoder())


def test_cc_is_actual_normalized_convex_combination():
    score, lexical, dense = convex_combination([0,10,20],[5,3,1],.25)
    np.testing.assert_allclose(score,[.25,.5,.75])
    np.testing.assert_allclose(lexical,[0,.5,1])
    np.testing.assert_allclose(dense,[1,.5,0])
    assert np.all(minmax([3,3,3]) == 0)
    with pytest.raises(ValueError): minmax([np.nan])
    with pytest.raises(ValueError): convex_combination([1],[1],1.1)


def test_sources_topics_and_dedup_apply_to_real_candidates():
    e = engine()
    results = e.search('AVL 树',top_k=20)
    assert len(results.results) == 2
    assert len({r['article_id'] for r in results.results}) == 2
    filtered = e.search('AVL 树',sources=['OI Wiki'],topics=['图'])
    assert len(filtered.results) == 1
    assert filtered.results[0]['title'] == '拓扑排序'
    assert e.search('AVL 树',sources=['OI Wiki'],topics=['树']).results == []


def test_query_caching_does_not_depend_on_filter():
    e = engine()
    assert not e.search('查找算法').query_cached
    assert e.search('查找算法',sources=['OI Wiki']).query_cached
    assert e.encoder.calls == 1
    e.search('AVL',alpha=0)
    assert e.encoder.calls == 1


def test_empty_and_long_queries_are_actionable_errors():
    e = engine()
    with pytest.raises(ValueError,match='请输入'): e.search('  ')
    with pytest.raises(ValueError,match='500'): e.search('树'*501)


def test_index_staleness_is_detected(tmp_path):
    (tmp_path/'index').mkdir()
    (tmp_path/'corpus.jsonl').write_text('{}\n')
    (tmp_path/'index/metadata.json').write_text(json.dumps({'corpus_sha256':'wrong','dimensions':2}))
    np.save(tmp_path/'index/embeddings.npy',np.ones((1,2)))
    with pytest.raises(ValueError,match='过期'): SearchEngine.load(tmp_path)


def test_html_is_escaped_and_external_urls_are_restricted():
    assert '<script>' not in highlight('<script>alert(1)</script> AVL','AVL')
    assert '<mark>AVL</mark>' in highlight('AVL 树','AVL')
    e = engine()
    e.documents[0]['title'] = '<script>bad</script>'
    e.documents[0]['url'] = 'javascript:alert(1)'
    result = render_results(e.search('AVL'), 'AVL')
    assert '<script>' not in result
    assert 'javascript:' not in result
    assert 'target="_blank"' in result


def test_tokenizer_preserves_chinese_and_technical_identifiers():
    tokens = tokenize('如何使用 C++ 的 AVL 树 和 Dijkstra 算法')
    assert 'c++' in tokens and 'avl' in tokens and 'dijkstra' in tokens
    assert '如何' not in tokens
    assert '并查集' in tokenize('并查集路径压缩')
