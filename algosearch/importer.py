import hashlib
import json
import re
from .config import DATA
from .corpus import extract_chunks, cpp_function
from .download import download, raw_file


def import_corpus(refresh=False, offline=False) -> dict:
    manifest = download(refresh=refresh, offline=offline)
    chunks, warnings, expanded = [], [], []
    for page in manifest['pages']:
        text = raw_file(page['repo'], page['revision'], page['path'], offline)
        meta = dict(page)
        author = re.search(r'^author:\s*(.+)$', text, re.M)
        if author: meta['authors'] = author.group(1)
        def resolve(filename, function, classname=''):
            chapter = page['path'].split('/')[1]
            path = f'codes/cpp/{chapter}/{filename}.cpp'
            try:
                code = raw_file(page['repo'], page['revision'], path, offline)
                snippet = cpp_function(code, function, classname) if function else code
                if snippet:
                    expanded.append(path + ':' + function)
                else:
                    warnings.append(f"未找到 C++ 函数：{path}:{function}")
                return snippet
            except Exception as exc:
                warnings.append(f"代码引用未展开：{path}:{function} ({type(exc).__name__})")
                return ''
        article_chunks = extract_chunks(text, meta, resolve if page['source'] == 'Hello 算法' else None)
        if not article_chunks: raise ValueError(f"未提取到正文：{page['path']}")
        chunks.extend(article_chunks)
        print(f"已整理 {article_chunks[0]['title']}：{len(article_chunks)} 个片段", flush=True)
    unique = {}
    for chunk in chunks:
        fingerprint = hashlib.sha256((chunk['article_id'] + ':' + chunk['heading'] + ':' + chunk['content']).encode()).hexdigest()
        if fingerprint not in unique: unique[fingerprint] = chunk
    corpus = '\n'.join(json.dumps(c, ensure_ascii=False) for c in unique.values()) + '\n'
    temporary = DATA / 'corpus.jsonl.tmp'
    temporary.write_text(corpus, encoding='utf-8')
    temporary.replace(DATA / 'corpus.jsonl')
    report = {'articles': len(manifest['pages']), 'chunks': len(unique),
              'topics': sorted({c['topic'] for c in chunks}),
              'sources': sorted({c['source'] for c in chunks}),
              'expanded_cpp_references': len(expanded), 'warnings': sorted(set(warnings)),
              'corpus_sha256': hashlib.sha256(corpus.encode()).hexdigest()}
    (DATA / 'import_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    import_corpus(args.refresh, args.offline)
