# Qwen GraphWire Expanded Evaluation Summary

Dataset: `data/eval/graphwire_eval.jsonl`

- 9 graph datasets
- 62 graph questions
- 7 graph encodings per question
- 434 total request rows

Predictions: `data/eval/qwen_predictions_expanded.jsonl`

Model: `qwen3-8b-instruct`

## Accuracy By Format

| Format | Accuracy | Avg chars | Avg approx tokens |
|---|---:|---:|---:|
| `graphwire_readable` | 49/62 = 79.0% | 661.4 | 165.4 |
| `json_graph` | 46/62 = 74.2% | 1064.6 | 266.1 |
| `graphwire_compact_v4` | 45/62 = 72.6% | 568.3 | 142.0 |
| `graphwire_compact_v1` | 44/62 = 71.0% | 553.0 | 138.2 |
| `graphwire_compact_v2` | 44/62 = 71.0% | 539.7 | 135.0 |
| `graphwire_compact_v5` | 43/62 = 69.4% | 581.5 | 145.4 |
| `graphwire_compact_v3` | 42/62 = 67.7% | 542.6 | 135.7 |

## Takeaway

`graphwire_readable` is still the easiest for Qwen to read, but it costs more tokens.

Among compact formats, `graphwire_compact_v4` is currently the best overall tradeoff: it is close to JSON accuracy while using about 47% fewer approximate tokens than JSON.

`graphwire_compact_v2` is the shortest compact version, but its accuracy is slightly lower than `v4`.

The scorer is intentionally simple and strict. Some answers are semantically correct but fail because the model returns display names instead of ids, such as `Ava and Ben` instead of `a1 and a2`.

