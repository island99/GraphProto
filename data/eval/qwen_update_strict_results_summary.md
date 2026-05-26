# Qwen GraphWire Strict Update Evaluation Summary

Dataset: `data/eval/graphwire_update_eval.jsonl`

- 38 graph update tasks
- 4 GraphWire encodings per task
- 152 total request rows
- Tasks include tags such as `batch_update`, `conditional_update`, `delete_node`, `cascade_delete_edges`, `merge_node`, `rename_node`, `rewire`, and `weighted`.

Predictions: `data/eval/qwen_update_predictions_strict.jsonl`

Model: `qwen3-8b-instruct`

## Scoring

- `graphwire_readable` and `graphwire_schema_table` are parsed back into `Graph` objects and compared for exact structural equality.
- Compact alias formats currently use fact-level checks because a full compact parser is not implemented yet.

## Accuracy By Format

| Format | Accuracy | Avg chars | Avg approx tokens |
|---|---:|---:|---:|
| `graphwire_compact_v4` | 32/38 = 84.2% | 653.3 | 163.4 |
| `graphwire_compact_v4_meta` | 32/38 = 84.2% | 793.7 | 198.4 |
| `graphwire_readable` | 28/38 = 73.7% | 700.1 | 175.2 |
| `graphwire_schema_table` | 25/38 = 65.8% | 674.5 | 168.5 |

## Hardest Tags

| Tag | Accuracy |
|---|---:|
| `conditional_add_edges` | 1/4 = 25.0% |
| `multi_step` | 10/20 = 50.0% |
| `preserve_others` | 12/24 = 50.0% |
| `add_edges` | 9/16 = 56.2% |
| `weighted` | 9/16 = 56.2% |
| `preserve_nodes` | 7/12 = 58.3% |
| `batch_update` | 12/20 = 60.0% |
| `cascade_delete_edges` | 18/28 = 64.3% |

## Takeaway

The harder update tasks are now useful: failures cluster around conditional edge creation, multi-step edits, preserving unrelated structure, weighted updates, batch updates, node deletion with cascading edge cleanup, and rewiring.

The next useful improvement is a parser for compact alias formats, so all formats can be scored with exact graph equivalence rather than fact-level checks.
