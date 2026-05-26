from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from graphproto import graph_diff, graphs_equal, parse_readable, parse_schema_table


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True, help="Update evaluation JSONL.")
    parser.add_argument("--predictions", required=True, help="JSONL with fields: id, prediction")
    args = parser.parse_args()

    rows = {row["id"]: row for row in read_jsonl(Path(args.dataset))}
    by_format = defaultdict(list)
    by_tag = defaultdict(list)
    misses = []
    for pred in read_jsonl(Path(args.predictions)):
        row = rows[pred["id"]]
        prediction = str(pred.get("prediction", ""))
        ok, reason = score_prediction(prediction, row)
        by_format[row["graph_format"]].append(ok)
        for tag in row.get("tags", []):
            by_tag[tag].append(ok)
        if not ok:
            misses.append((row, prediction, reason))

    print("By format:")
    for graph_format, values in sorted(by_format.items()):
        correct = sum(values)
        total = len(values)
        print(f"{graph_format}: {correct}/{total} = {correct / total:.1%}")

    print("\nBy tag:")
    for tag, values in sorted(by_tag.items()):
        correct = sum(values)
        total = len(values)
        print(f"{tag}: {correct}/{total} = {correct / total:.1%}")

    if misses:
        print("\nMisses:")
        for row, prediction, reason in misses[:60]:
            print(f"- {row['id']}")
            print(f"  reason: {reason}")
            print(f"  instruction: {row['instruction']}")
            print(f"  got: {prediction[:240].replace(chr(10), ' ')}")


def score_prediction(prediction: str, row: dict) -> tuple[bool, str]:
    if row["graph_format"] == "graphwire_readable":
        return strict_graph_score(prediction, row, parse_readable)
    if row["graph_format"] == "graphwire_schema_table":
        return strict_graph_score(prediction, row, parse_schema_table)
    ok = all(check in prediction for check in row["checks"]) and not any(
        reject in prediction for reject in row.get("rejects", [])
    )
    return ok, "fact checks" if ok else "missing required fact or contains rejected stale fact"


def strict_graph_score(prediction: str, row: dict, parser) -> tuple[bool, str]:
    try:
        actual = parser(prediction)
    except Exception as exc:
        return False, f"parse error: {exc}"
    try:
        expected = parser(row["expected_graph"])
    except Exception as exc:
        return False, f"expected parse error: {exc}"
    if graphs_equal(actual, expected):
        return True, "exact graph match"
    return False, ", ".join(graph_diff(actual, expected))


def read_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                yield json.loads(line)


if __name__ == "__main__":
    main()
