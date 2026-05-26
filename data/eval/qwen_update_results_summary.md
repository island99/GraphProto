# Qwen GraphWire Update Evaluation Summary

Dataset: `data/eval/graphwire_update_eval.jsonl`

- 12 graph update tasks
- 4 GraphWire encodings per task
- 48 total request rows

Predictions: `data/eval/qwen_update_predictions.jsonl`

Model: `qwen3-8b-instruct`

## Task

Each row gives:

- an old graph
- a natural-language update instruction
- the expected patch
- the expected full updated graph

The model is asked to output the full updated graph in the same GraphWire format as the input.

## Accuracy By Format

The current scorer checks key update facts and forbidden stale facts. It does not yet parse the whole graph.

| Format | Accuracy | Avg chars | Avg approx tokens |
|---|---:|---:|---:|
| `graphwire_compact_v4` | 12/12 = 100.0% | 635.2 | 158.9 |
| `graphwire_compact_v4_meta` | 12/12 = 100.0% | 776.0 | 193.9 |
| `graphwire_readable` | 12/12 = 100.0% | 683.3 | 171.1 |
| `graphwire_schema_table` | 12/12 = 100.0% | 656.3 | 163.9 |

## Takeaway

Qwen was able to apply all 12 update instructions under the current fact-level scorer.

This should be treated as a smoke test, not a strict structural benchmark. A parser-based evaluator is needed to verify that the entire generated graph is syntactically valid and semantically identical to the expected graph.

