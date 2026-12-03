from algosearch.corpus import clean_markdown, extract_chunks, cpp_function

META = {'title':'测试文档','path':'test.md','source':'Hello 算法','topic':'排序','url':'https://www.hello-algo.com/test/'}


def test_language_tabs_do_not_index_repeated_languages():
    text = '''# 测试文档
=== "Python"
    ```python
    python_only = 100
    ```
=== "C++"
    ```cpp
    int cpp_only = 100;
    ```
## 算法流程
这里介绍一个足够长的算法流程，以及它的时间复杂度和应用场景。
'''
    cleaned = clean_markdown(text)
    assert 'cpp_only' in cleaned and 'python_only' not in cleaned
    assert '===' not in cleaned
    chunks = extract_chunks(text,META)
    assert any('算法流程' in c['heading'] for c in chunks)
    assert all('python_only' not in c['content'] for c in chunks)


def test_source_macros_are_resolved_not_indexed():
    text = '# 快速排序\n\n```src\n[file]{quick_sort}-[class]{quick_sort}-[func]{partition}\n```'
    cleaned = clean_markdown(text,lambda f,n,c: 'int partition() { return 0; }')
    assert '[file]' not in cleaned and 'int partition' in cleaned


def test_cpp_extraction_ignores_string_and_comment_braces():
    source = 'int before() { return 0; }\nint partition(int x) {\n // }\n const char *s = "}";\n if (x) { return 1; }\n return 0;\n}\nint after() { return 2; }'
    result = cpp_function(source,'partition')
    assert 'return 0;' in result and 'after' not in result and 'before' not in result


def test_stable_ids_and_no_lost_metadata():
    text = '# 算法\n\n## 复杂度\n\n这是一个用于检索的完整算法说明段落，包含时间复杂度和边界条件。'
    a,b = extract_chunks(text,META),extract_chunks(text,META)
    assert a == b and len(a) == 1
    assert a[0]['url'] == META['url'] and '复杂度' in a[0]['heading']


def test_cpp_macros_map_snake_case_and_choose_correct_class():
    code = 'class QuickSort { public: void quickSort() { int base = 1; } };\nclass QuickSortTailCall { public: void quickSort() { int tail = 2; } };'
    result = cpp_function(code,'quick_sort','quick_sort_tail_call')
    assert 'tail = 2' in result and 'base = 1' not in result


def test_constructor_macro_resolves_class_name():
    code = 'class MaxHeap { public: MaxHeap(vector<int> nums) { build(nums); } };'
    assert 'build(nums)' in cpp_function(code, '__init__', 'max_heap')
