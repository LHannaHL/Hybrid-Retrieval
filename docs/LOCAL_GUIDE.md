# AlgoSearch · 数据结构与算法课程资料检索

免费本地运行的课程资料检索系统。输入术语或需求描述，查看相关章节、命中片段、代码和原文链接。使用 BM25 与中文语义向量进行 CC 融合，不调用生成式模型，不生成问答。

## 当前已可运行

在本项目目录打开终端：

```bash
./run.sh
```

也可双击 `启动检索.command` 在终端启动服务。浏览器访问 <http://127.0.0.1:7860>。关闭服务时，在运行终端按 `Ctrl+C`。端口被占用时可运行 `./run.sh --port 7861`。

已经配置 Python 3.12 虚拟环境、依赖、公开资料、中文模型和向量索引。首次语义搜索会加载模型，耗时通常高于后续搜索。首次下载完成后，检索可以离线进行；打开外部原文链接需要联网。服务只监听本机地址，不创建公共分享链接。

用 VS Code 打开整个项目目录，选择 `.venv/bin/python` 解释器；已提供 F5 启动与 pytest 配置。

## 使用

1. 输入算法术语（如“AVL 树旋转”）或需求描述（如“合并集合并判断是否同组”）。
2. 可按来源、课程主题筛选；留空代表全部。两种筛选同时生效。
3. 点击搜索；每篇文章展示最相关的一个片段，按融合分排序。
4. 展开“展开原文片段”阅读本地内容，点击标题或“查看原文”打开原网页。原文链接定位到文章，不保证定位到具体段落。
5. “检索设置”中可调结果数量与语义权重；“查看本次检索分数”可查看两路原分、归一化分及 CC 分。

## 资料范围与来源

当前共 **44 篇文章、354 个片段、10 个主题**：

- [Hello 算法](https://www.hello-algo.com/)：40 篇中文文章，涵盖复杂度、数组与链表、栈与队列、哈希表、树、堆、图、查找与排序。排除章节目录、总结和练习页面。
- [OI Wiki](https://oi-wiki.org/)：4 个专题——[并查集](https://oi-wiki.org/ds/dsu/)、[拓扑排序](https://oi-wiki.org/graph/topo/)、[最短路](https://oi-wiki.org/graph/shortest-path/)、[最小生成树](https://oi-wiki.org/graph/mst/)。并查集为独立主题，另外三项归入“图”。

仅下载选定 Markdown 和其中实际引用的 C++ 文件，不克隆完整仓库。按标题层级整理正文，以约 1,000 字符为目标分块；长代码块保持完整。Hello 算法的代码引用已展开为 C++，不执行下载的代码。图片与视频不参与检索。

本次资料固定到以下提交，完整清单在 `data/manifest.json`：

- Hello 算法：`e6bd76fb753374929829a9cfb1d330d4c85ad82e`
- OI Wiki：`e46d3cb05fa86a700da7b3025402153402c9efca`

资料更新可能改变文章和片段数量。每个片段保留来源、路径、版本、作者和许可信息。原始文本保存在 `data/raw/`，与本项目程序代码分开。

### 署名与许可

Hello 算法资料归 krahets 及各篇标注的贡献者所有，遵循 [CC BY-NC-SA 4.0](https://github.com/krahets/hello-algo/blob/main/LICENSE)。OI Wiki 资料归其贡献者所有，遵循其 [CC BY-SA 4.0 与 SATA 许可声明](https://oi-wiki.org/intro/about/)。检索语料是经文本清理、分块和 C++ 代码选择后的派生表示。继续分发资料或片段时应保留来源署名、版本及相应许可，并遵守原许可条件；程序代码不覆盖第三方资料的许可。

语义模型来自 [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)，按模型仓库的 MIT 许可使用；模型卡随本地模型保存。

## 检索流程

`选定资料 → 清理与分块 → BM25 / 语义向量 → 筛选候选 → 分别 Min–Max → CC → 文章去重 → 结果展示`

- **BM25**：jieba 中文分词，保留 C++、AVL、Dijkstra 等技术词。BM25 的统计量建立在全部片段上。
- **语义检索**：BGE-small-zh-v1.5，512 维归一化向量，CPU 精确余弦计算，无需向量数据库或 GPU。模型版本：`7999e1d3359715c523056ef9478215996d62a620`。查询加官方中文检索指令前缀，文档不加。
- **筛选**：先确定符合来源与主题的全部片段，再在该范围计算两路分数的 Min–Max。
- **归一化**：`s_norm = (s − min(s)) / (max(s) − min(s))`；分数全部相同时该路统一取 0。
- **CC**：`score = (1 − α) × BM25_norm + α × dense_norm`，默认 `α = 0.5`。这是可调初值，没有声称是经过标注集验证的最优参数。
- 按 CC 降序排序，同分按稳定片段 ID 排序，然后每篇文章保留最高分片段。`α=0` 时跳过语义编码，仅保留 BM25 有命中的文章；`α=1` 时仅由语义分决定顺序。

分数表示相对排序，不是正确概率。改变筛选范围会改变 Min–Max 与排序。即使查询超出资料范围，语义检索仍可能返回相对相近的文章，需要核对片段和原文。

## 环境与重建

Python **3.10–3.12**，推荐 3.12。当前环境为 macOS Apple Silicon / Python 3.12；不要求显卡或收费 API。虚拟环境不适合直接复制到另一台电脑，应在新电脑重新建立。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m algosearch.prepare
./run.sh
```

也可执行 `./setup.sh` 完成首次安装及准备。需确保 `python3` 为 3.10 或更新版本。已运行环境的完整版本记录在 `requirements-lock.txt`；跨平台优先使用 `requirements.txt`。

默认从 GitHub 与 Hugging Face 下载公开资料和模型。若 pip 默认源超时，可使用：

```bash
.venv/bin/python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

缓存、向量索引与更新：

```bash
# 仅用已有资料及本地模型，重新清理分块并建立索引
.venv/bin/python -m algosearch.prepare --offline
# 仅重新生成 corpus.jsonl 对应的向量
.venv/bin/python -m algosearch.prepare --index-only
# 显式更新公开资料到最新提交，再重建
.venv/bin/python -m algosearch.prepare --refresh
```

更改资料后重启网页服务。启动时会验证语料 SHA-256 与索引维度，拒绝使用过期索引。源码不要混用不同语义模型的向量；如替换模型，应删除旧模型目录、重新下载并重建全部文档向量。

## 验证

```bash
.venv/bin/python -m pytest -q
.venv/bin/python scripts/smoke_check.py
```

第一项检验融合公式、中文分词、筛选、去重、缓存、输入校验、HTML 转义、索引一致性及代码引用提取。第二项用真实本地模型执行 10 条代表性查询，要求目标文章出现在前 5 项，并检查筛选及两个权重端点；强制 Hugging Face 离线模式。检查记录写入 `logs/smoke_check.json`。这些是功能验收样例，不是完整的检索效果评测。

本机还已用独立浏览器检查实际网页搜索、示例按钮、片段展开、原文链接和 390px 视口，截图保存在 `docs/images/search-desktop.png` 与 `logs/ui-mobile.png`。可选脚本 `scripts/ui_check.cjs` 依赖额外的 Playwright 与 Microsoft Edge，不是运行检索系统的必要依赖。

## 项目结构

- `app.py`：Gradio 界面及本地服务。
- `algosearch/download.py`、`importer.py`、`corpus.py`：资料版本、下载、清理与分块。
- `algosearch/embeddings.py`、`prepare.py`：模型下载、CPU 编码、索引生成。
- `algosearch/search.py`、`tokenization.py`：检索、归一化、融合与筛选。
- `algosearch/presentation.py`：片段、高亮、链接与安全 HTML 展示。
- `data/`、`models/`：本机资料、索引及模型缓存；`logs/`：运行与验证记录。
- `tests/`、`scripts/`：自动化检查。

`.gitignore` 已排除环境、下载资料、模型、索引及日志，方便后续整理代码仓库；新电脑运行前须重新准备这些文件。

当前边界：只检索本地选定资料，不是全网搜索；不索引图片，不运行示例代码，不生成回答。编码输入最多 512 tokens，长片段尾部可能被截断，完整片段仍可展开阅读。
