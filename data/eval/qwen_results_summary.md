# Qwen GraphWire Evaluation Summary

- Endpoint: OpenAI-compatible Qwen endpoint
- Model: `qwen3-8b-instruct`
- Predictions: `data/eval/qwen_predictions_v4.jsonl`
- Dataset: earlier 140-row version of `data/eval/graphwire_eval.jsonl`

Note: the evaluation dataset has since been expanded to 434 rows. Re-run `scripts/run_qwen_eval.py` before treating these numbers as current benchmark results.

## Formats

- `graphwire_readable`: one node or edge per line.
- `graphwire_compact_v1`: alias legend, grouped nodes/edges, aliased properties.
- `graphwire_compact_v2`: densest grouped block syntax.
- `graphwire_compact_v3`: compact table syntax.
- `graphwire_compact_v4`: tuple-table syntax.
- `graphwire_compact_v5`: alias node/relation names, keep property names readable.
- `json_graph`: compact JSON baseline.

## Average Request Size

| Format | Avg chars | Approx tokens |
|---|---:|---:|
| graphwire_compact_v1 | 518.5 | 129.6 |
| graphwire_compact_v2 | 509.3 | 127.3 |
| graphwire_compact_v3 | 514.4 | 128.6 |
| graphwire_compact_v4 | 532.6 | 133.2 |
| graphwire_compact_v5 | 536.9 | 134.2 |
| graphwire_readable | 630.8 | 157.7 |
| json_graph | 1045.8 | 261.4 |

## Qwen Accuracy

| Format | Accuracy |
|---|---:|
| graphwire_readable | 16/20 = 80.0% |
| graphwire_compact_v4 | 14/20 = 70.0% |
| json_graph | 14/20 = 70.0% |
| graphwire_compact_v2 | 13/20 = 65.0% |
| graphwire_compact_v5 | 13/20 = 65.0% |
| graphwire_compact_v1 | 12/20 = 60.0% |
| graphwire_compact_v3 | 11/20 = 55.0% |

## Takeaway

`graphwire_compact_v4` is the best current compact candidate: it matches the JSON baseline accuracy while using roughly half the request size.

`graphwire_compact_v2` is the shortest, but the extra compression hurts graph reasoning on the social-network tasks.

`graphwire_compact_v5` helps weighted-edge questions, but it performs poorly on the family-network subset, so keeping property names alone is not enough.
