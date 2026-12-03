"""Deterministic Markdown cleanup and heading-aware chunking. Never executes source code."""
import hashlib
import html
import re
from markdown_it import MarkdownIt

PARSER = MarkdownIt('commonmark').enable('table')


def select_cpp_tabs(text: str) -> str:
    """Keep C++ tabs; leave ordinary fences and image sequences outside tabs intact."""
    out, in_tab, keep = [], False, True
    for line in text.splitlines():
        match = re.match(r'^\s{0,3}===\s+["\'](.+?)["\']\s*$', line)
        if match:
            in_tab = True
            keep = match.group(1).strip().lower() in {'c++', 'cpp'}
            continue
        if in_tab and line.strip() and not line.startswith(('    ', '\t')):
            in_tab, keep = False, True
        if not in_tab or keep:
            out.append(line[4:] if in_tab and line.startswith('    ') else line)
    return '\n'.join(out)


def cpp_function(source: str, name: str, class_name: str = '') -> str:
    """Find a C++ function, ignoring braces inside comments and quoted strings."""
    clean = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                   lambda m: ' ' * len(m.group()), source, flags=re.S)
    actual_class = ''
    if class_name:
        canonical = lambda value: re.sub(r'_', '', value).lower()
        for candidate in re.finditer(r'\bclass\s+(\w+)[^{;]*\{', clean):
            if canonical(candidate.group(1)) != canonical(class_name): continue
            actual_class = candidate.group(1)
            opening = clean.find('{', candidate.start(), candidate.end())
            depth = 1
            for i in range(opening+1, len(clean)):
                if clean[i] == '{': depth += 1
                elif clean[i] == '}': depth -= 1
                if depth == 0:
                    source = source[opening+1:i]
                    clean = clean[opening+1:i]
                    break
            break
    camel = re.sub(r'_([a-z])', lambda m: m.group(1).upper(), name).lstrip('_')
    alternatives = [name, camel, name.replace('_','')]
    if name == '__init__' and actual_class: alternatives.insert(0, actual_class)
    names = '|'.join(re.escape(n) for n in dict.fromkeys(alternatives))
    pattern = re.compile(r'\b(?:' + names + r')\s*\([^;{}]*\)\s*(?:const\s*)?(?:override\s*)?\{', re.I)
    match = pattern.search(clean)
    if not match:
        return ''
    start = source.rfind('\n', 0, match.start()) + 1
    opening = clean.find('{', match.start(), match.end())
    depth = 1
    for i in range(opening + 1, len(clean)):
        if clean[i] == '{': depth += 1
        elif clean[i] == '}': depth -= 1
        if not depth:
            return source[start:i + 1].strip()
    return ''


def clean_markdown(text: str, code_resolver=None) -> str:
    text = select_cpp_tabs(text)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    text = re.sub(r'^author:.*$', '', text, flags=re.M)
    text = re.sub(r'^---\s*\n.*?\n---\s*\n', '', text, count=1, flags=re.S)

    def expand(match):
        spec = match.group(1)
        filename = re.search(r'\[file\]\{([^}]+)\}', spec)
        function = re.search(r'\[func\]\{([^}]+)\}', spec)
        classname = re.search(r'\[class\]\{([^}]+)\}', spec)
        if code_resolver and filename:
            code = code_resolver(filename.group(1), function.group(1) if function else '', classname.group(1) if classname else '')
            if code:
                return '\n```cpp\n' + code + '\n```\n'
        return ''

    text = re.sub(r'```src\s*\n(.*?)\n\s*```', expand, text, flags=re.S)
    text = re.sub(r'^\s*(?:!!!|\?\?\?\+?)\s+\w+\s*(?:"([^"]*)")?\s*$',
                  lambda m: '\n' + (m.group(1) or '') + '\n', text, flags=re.M)
    return text


def inline_text(token) -> str:
    children = token.children or []
    return html.unescape(''.join(
        '\n' if child.type in {'softbreak', 'hardbreak'} else
        child.content if child.type in {'text', 'code_inline', 'image'} else ''
        for child in children
    )).strip()


def split_long(block: str, maximum=1000):
    if len(block) <= maximum: return [block]
    # Preserve code verbatim for source reading; the encoder applies its token limit.
    if block.startswith('```'): return [block]
    sentences = re.split(r'(?<=[。！？；\n])', block)
    pieces, current = [], ''
    for sentence in sentences:
        while len(sentence) > maximum:
            if current: pieces.append(current); current = ''
            pieces.append(sentence[:maximum]); sentence = sentence[maximum:]
        if len(current) + len(sentence) > maximum and current:
            pieces.append(current); current = ''
        current += sentence
    if current: pieces.append(current)
    return pieces


def extract_chunks(text: str, meta: dict, code_resolver=None, maximum=1000) -> list[dict]:
    tokens = PARSER.parse(clean_markdown(text, code_resolver))
    title, hierarchy, sections, blocks = meta['title'], [], [], []

    def flush():
        if blocks:
            sections.append((' / '.join(x[1] for x in hierarchy) or title, list(blocks)))
            blocks.clear()

    for i, token in enumerate(tokens):
        if token.type == 'heading_open':
            flush()
            level = int(token.tag[1])
            heading = inline_text(tokens[i + 1])
            while hierarchy and hierarchy[-1][0] >= level: hierarchy.pop()
            hierarchy.append((level, heading))
            if level == 1: title = heading.replace(' *', '').strip()
        elif token.type == 'inline' and (i == 0 or tokens[i - 1].type != 'heading_open'):
            content = inline_text(token)
            if content: blocks.append(content)
        elif token.type in {'fence', 'code_block'}:
            lang = token.info.split()[0] if token.info else ''
            if lang not in {'python', 'java', 'go', 'swift', 'rust', 'javascript', 'typescript', 'csharp', 'ruby', 'kotlin', 'dart'}:
                blocks.append(f'```{lang}\n{token.content.strip()}\n```')
    flush()
    article_id = hashlib.sha256((meta['source'] + ':' + meta['path']).encode()).hexdigest()[:16]
    result = []
    for heading, content_blocks in sections:
        groups, group = [], []
        for content in content_blocks:
            for piece in split_long(content, maximum):
                if group and len('\n\n'.join(group)) + len(piece) > maximum:
                    groups.append('\n\n'.join(group)); group = []
                group.append(piece)
        if group: groups.append('\n\n'.join(group))
        for body in groups:
            if len(body.strip()) < 25: continue
            key = f'{article_id}:{heading}:{len(result)}:{body}'
            result.append({**meta, 'title': title, 'article_id': article_id,
                           'chunk_id': hashlib.sha256(key.encode()).hexdigest()[:20],
                           'heading': heading, 'content': body,
                           'search_text': f"{meta['topic']}。{title}。{heading}。\n{body}"})
    return result
