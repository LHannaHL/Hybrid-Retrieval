import argparse
import logging
from pathlib import Path
from algosearch.config import ROOT, DATA
from algosearch.search import SearchEngine
from algosearch.presentation import render_results
import gradio as gr

LOGGER = logging.getLogger('algosearch')
CSS = '''
.gradio-container {max-width:1120px!important;margin:auto!important;background:#f7f8f5!important;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif!important}
footer {display:none!important}
.hero {padding:30px 4px 18px;border-bottom:1px solid #dce4dd;margin-bottom:12px}
.eyebrow {font-size:12px;letter-spacing:2px;color:#597765;font-weight:650}
.hero h1 {font-size:38px!important;letter-spacing:-1.3px;margin:12px 0 8px!important;color:#153e2c}
.hero p {color:#667269;font-size:15px;line-height:1.8;margin:0}
.corpus-stats {display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}
.corpus-stats span {background:#eaf0e9;color:#365a43;border-radius:5px;padding:5px 10px;font-size:12px}
#search-query textarea {font-size:16px!important}
#search-button {background:#1b5940!important;color:white!important;border:0!important}
.result-card {background:#fff;border:1px solid #dce4dd;border-radius:12px;padding:22px 26px;margin:14px 0;box-shadow:0 2px 5px #17382204}
.result-meta {display:flex;align-items:center;gap:9px;color:#6a776d;font-size:12px}
.rank-badge {font:12px ui-monospace,monospace;color:#246b49;background:#edf4ed;padding:3px 6px;border-radius:4px}
.result-card h3 {font-size:21px;margin:12px 0 6px!important;line-height:1.4}
.result-card h3 a {color:#173f2b!important;text-decoration:none!important}
.outbound {font-size:14px;color:#83a18e}
.result-heading {font-size:12px;color:#788279;line-height:1.6}
.result-snippet {font-size:14px;color:#38483d;line-height:1.95;margin:14px 0!important}
.result-snippet mark {background:#e7f0c9;color:#2b4820;border-radius:2px;padding:1px 2px}
.result-footer {display:flex;justify-content:space-between;gap:12px;border-top:1px solid #edf0eb;padding-top:14px;margin-top:14px;font-size:12px;color:#8a948c}
.result-footer a {font-weight:600;color:#2b7251!important;text-decoration:none}
.excerpt summary {color:#557661;font-size:12px;cursor:pointer;padding:5px 0}
.excerpt pre {white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f7f3;padding:15px;border-radius:6px;color:#3a4d40;font-size:12px;line-height:1.7;max-height:450px;overflow:auto}
.empty-state {text-align:center;padding:60px 20px;border:1px dashed #d1ddcf;border-radius:12px;margin:16px 0;background:#fafbf8;color:#7a887b}
.empty-state h3 {color:#41634b;font-size:18px;margin-bottom:8px}
@media(max-width:600px){.hero h1{font-size:28px!important}.result-card{padding:17px}.result-footer{flex-wrap:wrap}}
'''


def create_app(engine=None):
    startup_error = None
    if engine is None:
        try: engine = SearchEngine.load()
        except (FileNotFoundError, ValueError) as exc: startup_error = str(exc)
    sources = engine.sources if engine else ['Hello 算法', 'OI Wiki']
    topics = engine.topics if engine else []
    articles = engine.article_count if engine else 0
    chunks = len(engine.documents) if engine else 0

    def search(query, chosen_sources, chosen_topics, count, alpha):
        if engine is None:
            return f'⚠️ {startup_error}', '<div class="empty-state">请先完成资料与索引准备，然后重启应用。</div>', []
        try:
            response = engine.search(query, sources=chosen_sources, topics=chosen_topics, top_k=count, alpha=alpha)
            timing = f'{response.elapsed_ms/1000:.2f} 秒' if response.elapsed_ms >= 1000 else f'{response.elapsed_ms:.0f} 毫秒'
            status = f'找到 **{len(response.results)}** 篇资料 · 当前范围 {response.eligible_articles} 篇／{response.eligible_chunks} 个片段 · 用时 {timing}'
            if response.query_cached: status += ' · 查询向量已缓存'
            if not response.keyword_match and response.results: status += ' · 无关键词命中，建议核对语义结果'
            rows = [[r['rank'],r['title'],r['source'],round(r['bm25_score'],4),round(r['dense_score'],4),round(r['bm25_normalized'],4),round(r['dense_normalized'],4),round(r['score'],4)] for r in response.results]
            return status, render_results(response, query), rows
        except ValueError as exc:
            return f'提示：{exc}', '<div class="empty-state">调整查询后再次搜索。</div>', []
        except Exception:
            LOGGER.exception('检索失败')
            return '检索暂时失败，请查看 logs/app.log 并检查本地模型与索引。', '<div class="empty-state">服务仍在运行，请修复本地索引或重启后重试。</div>', []

    with gr.Blocks(title='AlgoSearch · 数据结构与算法资料检索', theme=gr.themes.Soft(primary_hue='emerald'), css=CSS) as app:
        gr.HTML(f'''<header class="hero"><div class="eyebrow">ALGOSEARCH / COURSE MATERIALS</div><h1>把算法知识，找到原处。</h1><p>按术语查找，也按需求描述。融合关键词与语义匹配，直接阅读可信来源。</p><div class="corpus-stats"><span>{articles} 篇精选资料</span><span>{chunks} 个检索片段</span><span>Hello 算法 × OI Wiki</span><span>本地运行 · CC 融合</span></div></header>''')
        with gr.Row():
            query = gr.Textbox(label='查找知识', placeholder='例如：如何合并集合并判断两个元素是否属于同一组', lines=2, max_lines=3, scale=7, elem_id='search-query')
            button = gr.Button('搜索资料', variant='primary', scale=1, min_width=110, elem_id='search-button')
        with gr.Row():
            source_filter = gr.Dropdown(sources, value=[], multiselect=True, label='资料来源（留空为全部）', scale=1)
            topic_filter = gr.Dropdown(topics, value=[], multiselect=True, label='课程主题（留空为全部）', scale=2)
        with gr.Accordion('检索设置', open=False):
            with gr.Row():
                top_k = gr.Slider(1,20,value=10,step=1,label='结果数量')
                alpha = gr.Slider(0,1,value=.5,step=.05,label='语义权重 α（0＝关键词，1＝语义）')
            gr.Markdown('两路分数在当前筛选范围内分别进行 Min–Max 归一化，再以 `(1−α) × BM25 + α × 语义` 融合。同一篇文章只展示最相关的片段。分数用于排序，不代表正确概率。')
        with gr.Row():
            example_buttons = [gr.Button(t, size='sm') for t in ['AVL 树旋转', '合并集合并判断是否同组', '安排存在先后依赖的任务', '快速排序的时间复杂度']]
        status = gr.Markdown('输入术语或需求描述开始搜索。首次搜索需要加载本地模型，随后相同查询可复用向量缓存。' if not startup_error else f'⚠️ {startup_error}')
        results = gr.HTML('<div class="empty-state"><h3>从一个术语，或一个需求开始</h3><p>搜索结果会显示章节、相关片段和原文入口；不生成问答内容。</p></div>')
        with gr.Accordion('查看本次检索分数', open=False):
            details = gr.Dataframe(headers=['排名','标题','来源','BM25原分','余弦相似度','BM25归一化','语义归一化','CC融合分'], datatype=['number','str','str','number','number','number','number','number'], value=[], interactive=False)
        gr.Markdown('资料版权归原作者所有。Hello 算法：CC BY-NC-SA 4.0；OI Wiki：CC BY-SA 4.0 与 SATA（以来源声明为准）。通过结果链接访问原文；文本与代码仅用于资料检索，不执行代码。')
        inputs, outputs = [query,source_filter,topic_filter,top_k,alpha], [status,results,details]
        button.click(search, inputs, outputs, api_name='search')
        query.submit(search, inputs, outputs, api_name=False)
        for example in example_buttons:
            def apply_example(s, t, k, a, text=example.value):
                return text, *search(text,s,t,k,a)
            example.click(apply_example, [source_filter,topic_filter,top_k,alpha], [query,*outputs], api_name=False)
    return app


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=7860)
    args = parser.parse_args()
    (ROOT / 'logs').mkdir(exist_ok=True)
    logging.basicConfig(filename=ROOT/'logs/app.log', level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    create_app().queue(default_concurrency_limit=2).launch(server_name='127.0.0.1', server_port=args.port, share=False, show_error=False)
