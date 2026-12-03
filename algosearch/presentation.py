"""Safe HTML presentation; source content is escaped, never executed."""
import html
import re
from urllib.parse import urlparse
from .tokenization import tokenize


def safe_url(url):
    parsed = urlparse(url)
    return html.escape(url, quote=True) if parsed.scheme == 'https' and parsed.hostname in {'www.hello-algo.com', 'oi-wiki.org'} else '#'


def highlight(text, query):
    words = sorted({w for w in tokenize(query) if len(w) > 1}, key=len, reverse=True)
    if not words: return html.escape(text)
    pattern = re.compile('|'.join(re.escape(w) for w in words[:20]), re.I)
    pieces, last = [], 0
    for match in pattern.finditer(text):
        pieces.extend([html.escape(text[last:match.start()]), '<mark>'+html.escape(match.group())+'</mark>'])
        last = match.end()
    return ''.join(pieces) + html.escape(text[last:])


def snippet(content, query, maximum=240):
    text = re.sub(r'```[^\n]*\n.*?```', ' [代码实现见展开片段] ', content, flags=re.S)
    text = re.sub(r'\s+', ' ', text).strip()
    words = [w for w in tokenize(query) if len(w) > 1]
    hits = [text.lower().find(w.lower()) for w in words if w.lower() in text.lower()]
    start = max(0, min(hits) - 65) if hits else 0
    end = min(len(text), start + maximum)
    return ('…' if start else '') + text[start:end] + ('…' if end < len(text) else '')


def render_results(response, query):
    if not response.results:
        return '<div class="empty-state"><h3>这个范围内没有结果</h3><p>可放宽主题或来源筛选，或换用其他关键词。</p></div>'
    cards = []
    for result in response.results:
        title, source, topic = [html.escape(result[k]) for k in ['title', 'source', 'topic']]
        heading = html.escape(result['heading'])
        url = safe_url(result['url'])
        cards.append(f'''<article class="result-card">
          <div class="result-meta"><span class="rank-badge">{result['rank']:02d}</span><span>{source}</span><span>／ {topic}</span></div>
          <h3><a href="{url}" target="_blank" rel="noopener noreferrer">{title}<span class="outbound"> ↗</span></a></h3>
          <div class="result-heading">{heading}</div>
          <p class="result-snippet">{highlight(snippet(result['content'], query), query)}</p>
          <details class="excerpt"><summary>展开原文片段</summary><pre>{html.escape(result['content'])}</pre></details>
          <div class="result-footer"><span>融合分数 {result['score']:.3f} · 非置信度</span><a href="{url}" target="_blank" rel="noopener noreferrer">查看原文 →</a></div>
        </article>''')
    return '<div class="results-list">'+''.join(cards)+'</div>'
