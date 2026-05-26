# GraphWire

GraphWire 是一个面向大模型的紧凑图通信格式。

它的目标很直接：把图结构放进 LLM 上下文时，尽量少花 token，同时保留足够的可读性，让模型能回答图问题、理解节点关系、生成图更新。

这个仓库提供：

- Python 图结构：`Node`、`Edge`、`Graph`、`Patch`
- 两种公开编码：Readable GraphWire 和 Compact GraphWire
- 从 triples、edge list、JSON Graph、NetworkX node-link JSON 转换
- 图问答评估集和图更新评估集
- 面向 OpenAI-compatible endpoint 的评估脚本，可以跑 Qwen、vLLM、本地模型服务等

## 背景

很多 agent 都需要把图结构传给模型：

- 知识图谱
- 实体关系图
- 引用网络
- 任务依赖图
- 工作流图
- 代码依赖图
- UI 状态图
- 用户、商品、事件关系图

直接用 JSON 很好懂，但字段重复很多：

```json
{
  "nodes": [{"id": "u1", "type": "Person", "name": "Ada"}],
  "edges": [{"source": "u1", "relation": "wrote", "target": "p1"}]
}
```

图一大，`source`、`target`、`relation`、`type`、`properties` 这些键会反复消耗 token。RDF/Turtle、JSON-LD、GraphML 也都很成熟，但它们主要面向更完整的图数据生态，不是专门为短 prompt 和 LLM 更新设计。

GraphWire 的定位是中间层：

- 文本格式，不是二进制
- 输出稳定，按行组织
- 比 JSON 更省 token
- 比纯压缩字符串更容易让模型读懂
- 方便校验和做 patch 更新

## 安装

```bash
python3 -m pip install -e .
```

开发环境：

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

如果本地没有 `pytest`，核心测试也是普通 Python 函数，可以直接调用。

## 快速示例

```python
from graphproto import Edge, Graph, Node

graph = Graph(
    nodes=[
        Node("u1", "Person", {"name": "Ada"}),
        Node("p1", "Paper", {"title": "Graph IR"}),
    ],
    edges=[
        Edge("u1", "wrote", "p1", {"year": 2026}),
    ],
)

print(graph.to_protocol())
print()
print(graph.to_compact_protocol())
```

Readable GraphWire：

```txt
n p1 Paper title="Graph IR"
n u1 Person name=Ada
e u1 wrote p1 year=2026
```

Compact GraphWire：

```txt
M nodes=2 edges=1 directed=true node_types=Paper,Person relations=wrote
H T=aliases; N=node table; E=edge table; src,dst=edge endpoints
T A=Paper B=Person C=name D=title E=wrote F=year
N A(id,D)=(p1,"Graph IR")
N B(id,C)=(u1,Ada)
E E(src,dst,F)=(u1,p1,2026)
```

`graph.to_compact_protocol()` 默认输出的就是 Compact GraphWire。它对应之前实验里的 `v4_meta`，现在作为最终公开版本。

## 格式说明

GraphWire 目前有两种公开图快照格式。

Readable GraphWire 适合人读和调试：

```txt
n <id> <type> [key=value ...]
e <source> <relation> <target> [key=value ...]
```

Compact GraphWire 适合放进 LLM 上下文：

```txt
M nodes=3 edges=2 directed=true node_types=Person,Paper relations=wrote,cites
H T=aliases; N=node table; E=edge table; src,dst=edge endpoints
T A=Paper B=Person C=cites D=name E=wrote F=year
N A=p1,p2
N B(id,D)=(u1,Ada)
E C(src,dst)=(p1,p2)
E E(src,dst,F)=(u1,p1,2026)
```

含义：

- `M` 是图的元信息，帮助模型快速知道规模、类型和关系
- `H` 是极短的格式提示
- `T` 是 alias 表，把短符号映射回类型、关系和属性名
- `N` 是节点表，按节点类型分组
- `E` 是边表，按关系类型分组
- `src,dst` 是边的两端

元信息和提示会多花一点 token，但在本地评估中明显提升了模型稳定性。所以仓库把这个版本定为最终 Compact GraphWire。

## Patch 更新

GraphWire 不只表达图快照，也表达图更新。

```python
from graphproto import Edge, Node, Patch

patch = Patch()
patch.add_node(Node("c1", "Concept", {"name": "token-saving graph protocol"}))
patch.add_edge(Edge("p1", "mentions", "c1"))
patch.update_node(Node("p1", "Paper", {"title": "Graph Protocol for LLMs"}))
patch.delete_edge("u1", "wrote", "p1")

print(patch.to_protocol())
```

输出：

```txt
+ n c1 Concept name="token-saving graph protocol"
+ e p1 mentions c1
~ n p1 Paper title="Graph Protocol for LLMs"
- e u1 wrote p1
```

适合的 agent 流程是：

1. 程序把当前图编码成 GraphWire
2. LLM 根据用户请求输出 patch 或完整更新后的图
3. 程序校验结果
4. 调用 `Graph.apply_patch()` 更新图

## 转换器

### 三元组

```python
from graphproto import from_triples

triples = [
    ("Ada", "wrote", "GraphIR"),
    ("GraphIR", "mentions", "token_saving"),
]

graph = from_triples(triples)
print(graph.to_compact_protocol())
```

### 边列表

```python
from graphproto import from_edge_list

edges = [
    ("0", "1", {"weight": 4}),
    ("0", "2", {"weight": 5}),
    ("1", "2", {"weight": 6}),
]

graph = from_edge_list(edges, relation="knows", node_type="Person")
print(graph.to_protocol())
```

### JSON Graph

```python
from graphproto import from_json_graph

graph = from_json_graph({
    "nodes": [
        {"id": "a", "type": "Person", "name": "Ada"},
        {"id": "b", "type": "Paper", "title": "Graph IR"},
    ],
    "edges": [
        {"source": "a", "target": "b", "relation": "wrote", "year": 2026},
    ],
})
```

### NetworkX Node-Link JSON

```python
from graphproto import from_node_link

graph = from_node_link({
    "nodes": [{"id": "a", "type": "Person"}, {"id": "b", "type": "Paper"}],
    "links": [{"source": "a", "target": "b", "relation": "wrote"}],
})
```

## 和已有工作的关系

已经有类似方向，但目标不完全一样。

### RDF / Turtle

[RDF Turtle](https://www.w3.org/TR/turtle/) 是 W3C 标准，用紧凑文本表达 RDF 图。它适合语义网、IRI、RDF 数据模型和标准互操作。

GraphWire 和 Turtle 都用文本表达图，但 GraphWire 更关注 LLM 上下文、短 prompt、patch 更新和轻量校验。如果你的数据已经是 RDF，并且需要语义网生态，Turtle 更合适。

### JSON-LD / GraphML

[JSON-LD](https://w3c.github.io/json-ld-syntax/) 更适合 Web 语义数据交换；GraphML 更偏通用图交换格式。它们表达能力强，但对 prompt 来说通常偏重、偏啰嗦。

GraphWire 的目标更像“给 LLM 读和改的图上下文”。

### Graphviz DOT / Mermaid

[Graphviz DOT](https://graphviz.org/doc/info/lang.html) 和 Mermaid 都很适合图展示、流程图、关系图渲染。

GraphWire 不处理布局、颜色、形状、渲染属性。它只关心语义图：

```txt
谁是节点，谁和谁有什么关系，属性是什么。
```

所以 GraphWire 更适合作为 agent 通信协议，而不是画图语言。

### LLM 图编码研究

也有研究直接讨论“如何把图编码成文本给 LLM”。例如 [Talk like a Graph: Encoding Graphs for Large Language Models](https://huggingface.co/papers/2310.04560) 系统比较了不同图文本编码方式对 LLM 图推理的影响。

GraphWire 更偏工程实现：

- 定义可复用格式
- 提供 Python 类和转换器
- 提供紧凑编码
- 提供评估集和评估脚本

## 评估

评估目标是回答一个问题：

```txt
省 token 是否牺牲了 LLM 可读性？
```

仓库里有两个 bench。

图问答评估：

- 9 个图数据集
- 62 个图问题
- 每个问题生成 9 种图表示，包括内部 ablation
- 共 558 条 request

图更新评估：

- 38 个更新任务
- 每个任务生成 4 种图表示
- 共 152 条 request
- 含 `multi_step`、`weighted`、`conditional_add_edges`、`cascade_delete_edges`、`preserve_others` 等 tag

生成并统计图问答评估集：

```bash
python3 scripts/generate_eval_dataset.py
python3 scripts/summarize_eval_dataset.py data/eval/graphwire_eval.jsonl
```

运行公开 mock runner：

```bash
python3 scripts/run_qwen_eval.py \
  --dataset data/eval/graphwire_eval.jsonl \
  --out data/eval/qwen_predictions.mock.jsonl
```

公开 runner 不会请求任何模型服务。它只生成确定性的占位预测，方便公开仓库测试数据集和评分流程，不暴露你的私有部署细节。

如果要跑真实模型，请在本地新建被 `.gitignore` 忽略的脚本，比如 `scripts/run_qwen_eval.local.py`，只要输出同样的 JSONL 结构即可：

```json
{"id": "row-id", "prediction": "model answer"}
```

评分：

```bash
python3 scripts/evaluate_predictions.py \
  --dataset data/eval/graphwire_eval.jsonl \
  --predictions data/eval/qwen_predictions.mock.jsonl \
  --out data/eval/qwen_results_summary.md
```

生成并评分图更新评估集：

```bash
python3 scripts/generate_update_eval_dataset.py
python3 scripts/summarize_update_eval_dataset.py data/eval/graphwire_update_eval.jsonl
python3 scripts/evaluate_update_predictions.py \
  --dataset data/eval/graphwire_update_eval.jsonl \
  --predictions data/eval/qwen_update_predictions.jsonl \
  --out data/eval/qwen_update_results_summary.md
```

## 本地结果

下面是一次本地 Qwen 评估结果。它不是通用排行榜，只是用来判断格式设计是否靠谱。

图问答：

| 格式 | 准确率 | 平均 prompt tokens |
| --- | ---: | ---: |
| Compact GraphWire | 80.6% | 190.1 |
| Readable GraphWire | 71.0% | 178.6 |
| JSON baseline | 72.6% | 279.3 |

图更新：

| 格式 | 严格准确率 | 平均 prompt tokens |
| --- | ---: | ---: |
| Compact GraphWire | 84.2% | 198.4 |
| Readable GraphWire | 73.7% | 175.2 |
| Schema-table ablation | 65.8% | 168.5 |

综合两个 bench，Compact GraphWire 是当前默认推荐：它保留了 alias/table 的压缩能力，又通过 `M` 和 `H` 给模型补了足够的上下文提示。

完整结果：

- [图问答结果](data/eval/qwen_results_new_variants_summary.md)
- [图更新结果](data/eval/qwen_update_strict_results_summary.md)

## 项目状态

这是一个早期原型。

已经实现：

- Python 图结构
- readable 图快照格式和 patch 格式
- 最终 Compact GraphWire 编码器
- 常见格式转换器
- 图问答和图更新评估脚本

下一步值得做：

- Compact GraphWire parser
- 更严格的 compact 更新评估
- 更大的真实图数据集
- 更多模型对比
- 以 patch 为主的更新 benchmark
