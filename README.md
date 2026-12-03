# AlgoSearch：面向数据结构与算法课程的混合检索系统

**AlgoSearch** 是一个面向数据结构与算法课程的资料检索系统。系统以 **Hybrid Retrieval（BM25 + Dense Embedding）** 为核心，使用 **Min–Max 归一化与凸组合（Convex Combination，CC）** 融合关键词与语义相关性，通过 Gradio Web 界面展示相关章节、原文片段和来源链接。

系统选取 **Hello 算法** 与 **OI Wiki** 的公开资料，在普通笔记本上通过 CPU 本地运行。用户既可以搜索“AVL 树旋转”等术语，也可以输入“合并集合并判断是否同组”等需求描述，直接找到可供阅读的课程资料。

## 项目概述

本项目围绕课程学习中的资料查找需求，串联公开资料下载、正文清理、章节分块、关键词检索、语义检索、分数融合与结果展示流程。系统支持来源及主题筛选，并保留文章标题、章节路径、资料版本和原文入口，方便从检索结果继续阅读原始资料。

当前功能是**资料检索与原文阅读**，不包含生成式问答、聊天或答案生成。

## 核心特性

- **混合检索**：BM25 匹配中文关键词与技术术语；BGE 中文向量模型匹配语义相近的内容。
- **CC 融合排序**：分别对两路分数做 Min–Max 归一化，再按可调权重融合，展示分数明细。
- **课程资料整理**：自动下载选定资料，按标题层级提取正文，展开 Hello 算法中的 C++ 代码引用。
- **来源与主题筛选**：支持 Hello 算法、OI Wiki 及课程主题的组合筛选。
- **片段与原文入口**：展示命中章节、关键词高亮、可展开片段与原网页链接；同一篇文章仅展示一个最相关片段。
- **Gradio Web 界面**：提供查询输入、示例按钮、筛选器、结果数量与语义权重设置。
- **免费本地运行**：CPU 计算，模型下载后可离线检索，无需收费 API 或 GPU。
- **自动化检查**：覆盖融合公式、筛选、去重、缓存与索引一致性，并提供真实模型查询检查脚本。

## 界面预览

![AlgoSearch 检索界面：查询、筛选器、结果片段与原文链接](docs/images/search-desktop.png)

## 系统流程

```text
公开课程资料（Hello 算法 / OI Wiki）
          │
          ▼
  下载与版本记录 → 正文清理 → 按章节分块
          │
          ├── 中文分词 → BM25 索引
          └── BGE 编码 → 本地文档向量

用户查询 + 来源 / 主题筛选
          │
          ├── BM25 关键词分数
          └── 查询向量与文档向量的余弦相似度
                    │
                    ▼
     当前筛选范围内分别 Min–Max 归一化
                    │
                    ▼
           CC 融合 → 排序 → 文章去重
                    │
                    ▼
      Gradio 展示章节、片段、分数与原文链接
```

## 资料范围

当前本机已导入 **44 篇文章、354 个片段、10 个主题**。首次下载及后续更新以实际拉取的来源版本为准，数量可能变化。

| 来源 | 选取范围 |
| --- | --- |
| [Hello 算法](https://www.hello-algo.com/) | 40 篇中文文章，覆盖复杂度分析、数组与链表、栈与队列、哈希表、树、堆、图、查找与排序 |
| [OI Wiki](https://oi-wiki.org/) | [并查集](https://oi-wiki.org/ds/dsu/)、[拓扑排序](https://oi-wiki.org/graph/topo/)、[最短路](https://oi-wiki.org/graph/shortest-path/)、[最小生成树](https://oi-wiki.org/graph/mst/) |

并查集为独立筛选主题，其余三个 OI Wiki 专题归入“图”。Hello 算法不导入章节目录、总结与练习页面。

系统只下载选定 Markdown 及实际引用的 C++ 文件，不克隆完整资料仓库。文本按章节分块，目标长度约为 1,000 字符；长代码块保持完整。图片和视频暂不参与索引。

## 项目结构

```text
.
├── app.py                      # Gradio 界面与服务入口
├── algosearch/
│   ├── config.py               # 项目路径、资料专题与模型配置
│   ├── download.py             # 公开资料下载与提交版本记录
│   ├── corpus.py               # Markdown 清理、代码引用提取与分块
│   ├── importer.py             # 语料导入与元数据保存
│   ├── embeddings.py           # 本地 BGE 模型下载与 CPU 编码
│   ├── prepare.py              # 资料与向量索引准备入口
│   ├── tokenization.py         # 中文分词、技术词与停用词
│   ├── search.py               # BM25、语义计算、CC 融合与筛选
│   └── presentation.py         # 片段、高亮、原文链接与 HTML 展示
├── scripts/
│   ├── smoke_check.py          # 真实本地模型查询检查
│   └── ui_check.cjs            # 可选浏览器交互检查
├── tests/                      # 自动测试
├── docs/                       # 运行细节与界面截图
├── data/                       # 运行时生成：资料、语料与向量索引
├── models/                     # 运行时下载：中文语义模型
├── logs/                       # 运行时生成：日志与检查记录
├── requirements.txt            # 项目依赖
├── requirements-lock.txt       # 已验证环境的完整依赖版本
├── setup.sh                    # 环境安装与资料准备
├── run.sh                      # 本地启动脚本
└── 启动检索.command             # macOS 双击启动入口
```

`data/`、`models/`、`logs/` 和 `.venv/` 中的运行产物不随 Git 仓库上传；首次运行需执行准备步骤。

## 主要文件说明

### 资料与索引构建

- [download.py](algosearch/download.py)：从 GitHub 下载选定文章，记录来源提交版本并缓存原始文件。
- [corpus.py](algosearch/corpus.py) / [importer.py](algosearch/importer.py)：清理 Markdown、选择 C++ 代码、按标题层级分块，保存来源、主题和原文地址。
- [embeddings.py](algosearch/embeddings.py) / [prepare.py](algosearch/prepare.py)：下载语义模型，生成归一化文档向量，并保存语料校验信息。

### 混合检索

- [tokenization.py](algosearch/tokenization.py)：jieba 中文分词与技术词处理，保留 C++、AVL、Dijkstra 等术语。
- [search.py](algosearch/search.py)：完成关键词与语义分数计算、Min–Max、CC、来源与主题筛选、文章去重和查询向量缓存。

### 交互与验证

- [app.py](app.py)：查询、筛选、权重调整、结果状态及分数明细界面。
- [presentation.py](algosearch/presentation.py)：渲染命中片段、关键词高亮与原文链接。
- [tests/](tests/) / [smoke_check.py](scripts/smoke_check.py)：自动化功能检查及真实模型查询验收。

## 技术栈

| 模块 | 实现 |
| --- | --- |
| 开发语言 | Python，推荐 3.12 |
| Web 界面 | Gradio 5.49.1 |
| 稀疏检索 | rank-bm25 + jieba |
| 语义模型 | BAAI/bge-small-zh-v1.5 |
| 向量编码 | Sentence Transformers + PyTorch，CPU |
| 相似度计算 | NumPy，512 维向量的精确余弦计算 |
| 语料处理 | Markdown-it-py、标题层级分块与 C++ 引用提取 |
| 索引存储 | JSONL + NumPy `.npy` 文件 |
| 自动测试 | pytest |

## 快速开始

### 1. 环境配置

下载仓库并进入项目根目录：

```bash
git clone https://github.com/LHannaHL/Hybrid-Retrieval.git
cd Hybrid-Retrieval
```

使用 **Python 3.10–3.12**，推荐 3.12；本项目已在 macOS Apple Silicon / Python 3.12 上验证。

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Windows 提供等价启动命令，当前尚未实机验证。跨平台优先使用 `requirements.txt`；`requirements-lock.txt` 记录本次已运行环境的完整版本。

### 2. 下载资料、模型并建立索引

```bash
.venv/bin/python -m algosearch.prepare
```

Windows 将上述解释器路径替换为 `.\.venv\Scripts\python.exe`。

该命令从 GitHub 下载选定资料，从 Hugging Face 下载中文 BGE 模型，然后生成语料和文档向量。首次准备需要联网；同一资料版本已有本地缓存时会复用原文件。资料版本保存在 `data/manifest.json`，导入统计在 `data/import_report.json`。

### 3. 启动 Web 界面

```bash
.venv/bin/python app.py
```

打开 **<http://127.0.0.1:7860>**。已准备好的 macOS / Linux 环境也可使用 `./run.sh`，macOS 可双击 `启动检索.command`。

服务默认只监听本机，`share=False`。终端按 `Ctrl+C` 停止；若端口被占用，可使用 `./run.sh --port 7861`。首次语义查询需要加载模型，通常比后续查询慢。

macOS / Linux 也可用 `./setup.sh` 一次完成依赖安装和资料准备。更多本机操作及版本记录见 [本地运行说明](docs/LOCAL_GUIDE.md)。

## 使用示例

### Web 检索

| 查询 | 希望查找的资料 |
| --- | --- |
| `AVL 树旋转` | AVL 树及旋转过程 |
| `合并集合并判断是否同组` | 并查集 |
| `安排存在先后依赖的任务` | 拓扑排序 |
| `Dijkstra 负权边` | 最短路及算法适用条件 |
| `找出最大的k个元素` | Top-k 问题 |

输入查询后，可按来源和主题缩小范围。结果展示标题、章节、命中片段与原文链接；展开片段阅读本地正文，点击“查看原文”访问来源网页。链接定位到文章层级。

### Python 调用

在资料与索引准备完成后，于项目根目录运行：

```python
from algosearch.search import SearchEngine

engine = SearchEngine.load()
response = engine.search(
    "拓扑排序如何安排有先后依赖的任务",
    sources=["OI Wiki"],
    topics=["图"],
    top_k=5,
    alpha=0.5,
)

for result in response.results:
    print(result["rank"], result["title"], result["heading"])
    print(result["content"])
    print(result["url"])
```

## 配置与融合方式

主要配置见 [config.py](algosearch/config.py)；查询参数可以直接在界面调整。

| 参数 | 默认值或规则 |
| --- | --- |
| 返回数量 | 10 篇，可设为 1–20 |
| 语义权重 `α` | 0.5，可设为 0–1 |
| 来源 / 主题 | 留空为全部；两类条件同时生效 |
| 编码设备 | CPU，最多使用 4 个 PyTorch 线程 |
| 查询编码 | 加中文检索指令前缀，文档不加 |
| 编码长度 | 最多 512 tokens |
| 查询向量缓存 | 最多 128 个查询 |

在**当前筛选范围内的全部片段**上，对 BM25 分数与余弦相似度分别归一化：

```text
BM25_norm(d)  = (BM25(d)  − min(BM25))  / (max(BM25)  − min(BM25))
Dense_norm(d) = (Dense(d) − min(Dense)) / (max(Dense) − min(Dense))
CC(d) = (1 − α) × BM25_norm(d) + α × Dense_norm(d)
```

某一路的分数全部相同时，该路归一化分数统一取 0。BM25 的词项统计来自全部语料。融合后按分数排序，再对文章去重，每篇保留得分最高的片段。

- `α=0`：只依据 BM25，跳过语义编码，只返回有关键词命中的文章。
- `α=1`：只依据语义相似度。
- 默认 `α=0.5` 是可调起点，尚未通过独立标注集确定最优权重。

分数用于相对排序，不表示正确概率。改变筛选范围也会改变归一化分数与排序。

## 测试与验证

```bash
# 公式、分词、筛选、去重、缓存、输入与索引检查
.venv/bin/python -m pytest -q

# 真实本地模型、10 条代表性查询及筛选检查
.venv/bin/python scripts/smoke_check.py
```

当前本机验证结果：

- **13 项自动测试通过**。
- **10 条代表性查询的目标文章均出现在前 5 项**，部分查询目标不是第一名。
- 来源及主题组合筛选、空交集、查询缓存、两个权重端点检查通过。
- 实际网页的搜索、示例按钮、片段展开、原文链接及 390px 视口检查通过。

`smoke_check.py` 强制 Hugging Face 离线模式，使用实际本地模型，结果写入 `logs/smoke_check.json`。这些样例用于功能验收，不能替代完整的检索效果评测。

可选的 [ui_check.cjs](scripts/ui_check.cjs) 需要额外准备 Playwright 与 Microsoft Edge；它不是运行检索系统的必要依赖。

## 资料更新与常见问题

```bash
# 使用已缓存资料和模型重新整理语料并建立向量
.venv/bin/python -m algosearch.prepare --offline

# 仅为当前 corpus.jsonl 重新生成向量
.venv/bin/python -m algosearch.prepare --index-only

# 更新课程资料到新的来源提交版本
.venv/bin/python -m algosearch.prepare --refresh
```

- **安装超时**：可使用 `pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt`；解释器仍选择项目虚拟环境。
- **下载失败**：检查是否能访问 GitHub 和 Hugging Face；重新执行准备命令会复用已有资料缓存。
- **资料或索引缺失**：运行 `python -m algosearch.prepare`。仓库不包含大体积运行产物。
- **索引过期**：系统会校验语料 SHA-256；按提示重新建立索引，并重启网页服务。
- **换电脑运行**：重新创建虚拟环境并下载资料与模型，不直接复制 `.venv`。
- **查询偏离课程范围**：语义检索仍可能返回相对相近的内容，应核对片段与原文。
- **长文本或代码**：完整片段可展开阅读，但编码超过 512 tokens 的部分会被截断。

## 资料来源与致谢

- [Hello 算法](https://github.com/krahets/hello-algo)：krahets 与各篇标注的贡献者，遵循 [CC BY-NC-SA 4.0](https://github.com/krahets/hello-algo/blob/main/LICENSE)。
- [OI Wiki](https://github.com/OI-wiki/OI-wiki)：OI Wiki 贡献者，遵循其 [CC BY-SA 4.0 与 SATA 声明](https://oi-wiki.org/intro/about/)。
- [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)：中文语义模型，模型仓库标注 MIT 许可。
- [Srchycz/os-bot-](https://github.com/Srchycz/os-bot-)：本 README 的章节组织参考该课程项目，项目功能按 AlgoSearch 的实际实现撰写。

资料经正文清理、分块与 C++ 代码选择后用于检索，片段保留来源、路径、版本、作者和许可元数据。公开课程资料、模型及其缓存不随本仓库上传。若另行分发原文或片段，应保留署名并遵守对应许可；第三方资料的许可与本项目程序代码分别适用。
