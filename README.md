# GraphWire

GraphWire is a compact, LLM-friendly graph wire format.

[中文 README](README.zh-CN.md)

It is meant for one practical job: send graph context to a language model with fewer tokens, while keeping enough structure for the model to answer questions and produce graph updates.

This repository provides:

- a small Python graph model: `Node`, `Edge`, `Graph`, `Patch`
- two public encodings: Readable GraphWire and Compact GraphWire
- converters from triples, edge lists, JSON Graph, and NetworkX node-link JSON
- QA and graph-update evaluation datasets
- scripts for OpenAI-compatible endpoints such as Qwen, vLLM, and local model servers

## Why

Graphs are useful context for agents:

- knowledge graphs
- entity relationship maps
- citation networks
- task dependency graphs
- workflow graphs
- code dependency graphs
- UI state graphs

JSON is easy to read, but it repeats keys such as `source`, `target`, `relation`, `type`, and `properties`. RDF/Turtle and GraphML are mature formats, but they target broader graph ecosystems rather than short LLM prompts.

GraphWire sits in the middle:

- text, not binary
- deterministic and line-oriented
- compact enough for prompts
- readable enough for LLM reasoning
- simple enough to validate and patch

## Install

```bash
python3 -m pip install -e .
```

For development:

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

If `pytest` is not installed, the core tests are also plain Python functions and can be called directly.

## Quick Demo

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

Readable GraphWire:

```txt
n p1 Paper title="Graph IR"
n u1 Person name=Ada
e u1 wrote p1 year=2026
```

Compact GraphWire:

```txt
M nodes=2 edges=1 directed=true node_types=Paper,Person relations=wrote
H T=aliases; N=node table; E=edge table; src,dst=edge endpoints
T A=Paper B=Person C=name D=title E=wrote F=year
N A(id,D)=(p1,"Graph IR")
N B(id,C)=(u1,Ada)
E E(src,dst,F)=(u1,p1,2026)
```

Compact GraphWire is the default output of `graph.to_compact_protocol()`.

## Format

GraphWire has two public snapshot formats.

Readable GraphWire is the human-facing form:

```txt
n <id> <type> [key=value ...]
e <source> <relation> <target> [key=value ...]
```

Compact GraphWire is the LLM-context form:

```txt
M nodes=3 edges=2 directed=true node_types=Person,Paper relations=wrote,cites
H T=aliases; N=node table; E=edge table; src,dst=edge endpoints
T A=Paper B=Person C=cites D=name E=wrote F=year
N A=p1,p2
N B(id,D)=(u1,Ada)
E C(src,dst)=(p1,p2)
E E(src,dst,F)=(u1,p1,2026)
```

Meaning:

- `M` gives graph metadata for quick orientation
- `H` gives a tiny decoding hint
- `T` maps short aliases back to types, relations, and property names
- `N` defines node tables grouped by node type
- `E` defines edge tables grouped by relation
- `src,dst` are edge endpoints

The metadata and hint cost a few tokens, but they improved model accuracy in our local evaluation. That is why this repo treats this format as the final Compact GraphWire format.

## Patch Demo

GraphWire also includes a readable patch format for graph updates:

```python
from graphproto import Edge, Node, Patch

patch = Patch()
patch.add_node(Node("c1", "Concept", {"name": "token-saving graph protocol"}))
patch.add_edge(Edge("p1", "mentions", "c1"))
patch.update_node(Node("p1", "Paper", {"title": "Graph Protocol for LLMs"}))
patch.delete_edge("u1", "wrote", "p1")

print(patch.to_protocol())
```

Output:

```txt
+ n c1 Concept name="token-saving graph protocol"
+ e p1 mentions c1
~ n p1 Paper title="Graph Protocol for LLMs"
- e u1 wrote p1
```

The intended agent workflow is:

1. send the current graph as GraphWire
2. ask the model for a patch or updated graph
3. validate the result
4. apply it with `Graph.apply_patch()`

## Converters

### Triples

```python
from graphproto import from_triples

triples = [
    ("Ada", "wrote", "GraphIR"),
    ("GraphIR", "mentions", "token_saving"),
]

graph = from_triples(triples)
print(graph.to_compact_protocol())
```

### Edge List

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

## Evaluation

The evaluation checks whether token saving hurts LLM readability.

There are two benches:

- graph QA: answer questions using a provided graph
- graph update: read an old graph plus an instruction, then output the updated graph

Current graph QA set:

- 9 graph datasets
- 62 graph questions
- 9 encodings per question, including internal ablations
- 558 total request rows

Current graph update set:

- 38 update tasks
- 4 encodings per task
- 152 total request rows
- task tags such as `multi_step`, `weighted`, `conditional_add_edges`, `cascade_delete_edges`, and `preserve_others`

Generate and summarize the QA set:

```bash
python3 scripts/generate_eval_dataset.py
python3 scripts/summarize_eval_dataset.py data/eval/graphwire_eval.jsonl
```

Run the public mock runner:

```bash
python3 scripts/run_qwen_eval.py \
  --dataset data/eval/graphwire_eval.jsonl \
  --out data/eval/qwen_predictions.mock.jsonl
```

The public runner does not call a model. It writes deterministic placeholder predictions so the dataset and scoring pipeline can be tested without exposing private deployment details.

For real model evaluation, create your own ignored local runner, for example `scripts/run_qwen_eval.local.py`, and write predictions in the same JSONL shape:

```json
{"id": "row-id", "prediction": "model answer"}
```

Score QA predictions:

```bash
python3 scripts/evaluate_predictions.py \
  --dataset data/eval/graphwire_eval.jsonl \
  --predictions data/eval/qwen_predictions.mock.jsonl \
  --out data/eval/qwen_results_summary.md
```

Generate and score the update set:

```bash
python3 scripts/generate_update_eval_dataset.py
python3 scripts/summarize_update_eval_dataset.py data/eval/graphwire_update_eval.jsonl
python3 scripts/evaluate_update_predictions.py \
  --dataset data/eval/graphwire_update_eval.jsonl \
  --predictions data/eval/qwen_update_predictions.jsonl \
  --out data/eval/qwen_update_results_summary.md
```

## Local Results

These are local Qwen results from the bundled datasets. They are not a universal leaderboard; they are a sanity check for the format.

Graph QA:

| Format | Accuracy | Avg prompt tokens |
| --- | ---: | ---: |
| Compact GraphWire | 80.6% | 190.1 |
| Readable GraphWire | 71.0% | 178.6 |
| JSON baseline | 72.6% | 279.3 |

Graph update:

| Format | Strict accuracy | Avg prompt tokens |
| --- | ---: | ---: |
| Compact GraphWire | 84.2% | 198.4 |
| Readable GraphWire | 73.7% | 175.2 |
| Schema-table ablation | 65.8% | 168.5 |

Across the two benches, Compact GraphWire is the default recommendation: it keeps the alias/table compression, but adds just enough metadata for the model to orient itself.

Full result summaries:

- [QA summary](data/eval/qwen_results_new_variants_summary.md)
- [Update summary](data/eval/qwen_update_strict_results_summary.md)

## Related Work

GraphWire overlaps with existing graph formats, but it has a narrower target.

- RDF/Turtle: excellent for RDF and semantic web interoperability
- JSON-LD: strong for linked data on the web
- GraphML: general-purpose graph exchange
- Graphviz DOT and Mermaid: graph visualization and diagrams
- graph-to-text prompting research: useful for understanding how LLMs reason over serialized graphs

GraphWire is for LLM graph context: short prompts, deterministic text, graph updates, and lightweight validation.

## Project Status

This is an early prototype.

Implemented:

- Python graph classes
- readable snapshot and patch formats
- final Compact GraphWire encoder
- conversion helpers
- QA and update evaluation scripts

Next useful work:

- parser for Compact GraphWire
- stricter compact update evaluation
- larger real-world graph datasets
- more model comparisons
- patch-first update benchmark
