"""Fetch only selected public text files at pinned commits, without cloning assets."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import time
import urllib.request
from .config import DATA, HELLO_TOPICS, OI_PAGES


def request(url: str) -> str:
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'AlgoSearch-CourseProject/1.0'})
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read().decode('utf-8')
        except Exception:
            if attempt == 2: raise
            time.sleep(1 + attempt)


def raw_file(repo: str, revision: str, path: str, offline=False) -> str:
    destination = DATA / 'raw' / repo.split('/')[-1] / revision / path
    if destination.exists(): return destination.read_text(encoding='utf-8')
    if offline: raise FileNotFoundError(f'离线资料不存在：{destination}')
    content = request(f'https://raw.githubusercontent.com/{repo}/{revision}/{path}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + '.tmp')
    temporary.write_text(content, encoding='utf-8')
    temporary.replace(destination)
    return content


def download(refresh=False, offline=False) -> dict:
    DATA.mkdir(exist_ok=True)
    manifest_path = DATA / 'manifest.json'
    if manifest_path.exists() and not refresh:
        manifest = json.loads(manifest_path.read_text())
    else:
        if offline: raise FileNotFoundError('尚无资料清单，请先联网导入。')
        revisions = {}
        for repo, branch in [('krahets/hello-algo', 'main'), ('OI-wiki/OI-wiki', 'master')]:
            revisions[repo] = json.loads(request(f'https://api.github.com/repos/{repo}/commits/{branch}'))['sha']
        repo, revision = 'krahets/hello-algo', revisions['krahets/hello-algo']
        config = raw_file(repo, revision, 'mkdocs.yml')
        paths = list(dict.fromkeys(re.findall(r'(chapter_[A-Za-z_]+/[A-Za-z0-9_\-]+\.md)', config)))
        pages = []
        for path in paths:
            directory, filename = path.split('/')
            if directory not in HELLO_TOPICS or filename in {'index.md', 'summary.md', 'exercises.md'}:
                continue
            pages.append({'source': 'Hello 算法', 'repo': repo, 'revision': revision,
                          'path': 'docs/' + path, 'topic': HELLO_TOPICS[directory],
                          'title': filename[:-3], 'url': f'https://www.hello-algo.com/{path[:-3]}/',
                          'authors': 'krahets 与 Hello 算法贡献者',
                          'license': 'CC BY-NC-SA 4.0',
                          'license_url': 'https://github.com/krahets/hello-algo/blob/main/LICENSE'})
        repo, revision = 'OI-wiki/OI-wiki', revisions['OI-wiki/OI-wiki']
        for path, (title, topic) in OI_PAGES.items():
            pages.append({'source': 'OI Wiki', 'repo': repo, 'revision': revision,
                          'path': 'docs/' + path, 'topic': topic, 'title': title,
                          'url': f'https://oi-wiki.org/{path[:-3]}/', 'authors': 'OI Wiki contributors',
                          'license': 'CC BY-SA 4.0 + SATA（以来源声明为准）',
                          'license_url': 'https://oi-wiki.org/intro/about/'})
        manifest = {'schema': 1, 'retrieved_at': datetime.now(timezone.utc).isoformat(),
                    'revisions': revisions, 'pages': pages}
        # License and provenance copies remain separate from our application source.
        raw_file('krahets/hello-algo', revisions['krahets/hello-algo'], 'LICENSE')
        raw_file('OI-wiki/OI-wiki', revisions['OI-wiki/OI-wiki'], 'README.md')
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    def get(page):
        content = raw_file(page['repo'], page['revision'], page['path'], offline)
        print(f"资料已就绪：{page['source']} / {page['path']} ({len(content)} 字符)", flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(get, manifest['pages']))
    return manifest


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--offline', action='store_true')
    args = parser.parse_args()
    result = download(args.refresh, args.offline)
    print(f"共 {len(result['pages'])} 篇资料。", flush=True)
