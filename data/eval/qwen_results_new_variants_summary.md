# Qwen GraphWire New Variants Evaluation Summary

Dataset: `data/eval/graphwire_eval.jsonl`

- 9 graph datasets
- 62 graph questions
- 9 graph encodings per question
- 558 total request rows

Predictions: `data/eval/qwen_predictions_new_variants.jsonl`

Model: `qwen3-8b-instruct`

## Accuracy By Format

| Format | Accuracy | Avg chars | Avg approx tokens |
|---|---:|---:|---:|
| `graphwire_compact_v4_meta` | 50/62 = 80.6% | 760.4 | 190.1 |
| `graphwire_schema_table` | 49/62 = 79.0% | 648.4 | 162.0 |
| `graphwire_compact_v3` | 46/62 = 74.2% | 595.6 | 148.9 |
| `graphwire_compact_v4` | 46/62 = 74.2% | 621.3 | 155.4 |
| `graphwire_compact_v2` | 45/62 = 72.6% | 592.7 | 148.2 |
| `json_graph` | 45/62 = 72.6% | 1117.6 | 279.3 |
| `graphwire_readable` | 44/62 = 71.0% | 714.4 | 178.6 |
| `graphwire_compact_v1` | 43/62 = 69.4% | 606.0 | 151.5 |
| `graphwire_compact_v5` | 43/62 = 69.4% | 634.5 | 158.6 |

## Takeaway

`graphwire_compact_v4_meta` is the highest-accuracy format in this run. The metadata and short hint appear to help Qwen interpret the graph, but it costs more tokens than plain compact encodings.

`graphwire_schema_table` is the best balanced new candidate: it beats JSON and readable accuracy in this run while using much fewer tokens than JSON and fewer tokens than readable.

The scorer is strict string matching. Some model answers are semantically plausible but counted wrong, such as returning actor display names instead of node ids.

