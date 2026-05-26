from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", help="Update evaluation JSONL path.")
    args = parser.parse_args()

    by_format = defaultdict(lambda: {"rows": 0, "chars": 0, "approx_tokens": 0})
    by_dataset = defaultdict(int)
    with Path(args.dataset).open("r", encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            bucket = by_format[row["graph_format"]]
            bucket["rows"] += 1
            bucket["chars"] += row["stats"]["chars"]
            bucket["approx_tokens"] += row["stats"]["approx_tokens"]
            by_dataset[row["dataset"]] += 1

    print("By format:")
    for graph_format, bucket in sorted(by_format.items()):
        rows = bucket["rows"]
        print(
            f"{graph_format}: rows={rows}, "
            f"avg_chars={bucket['chars'] / rows:.1f}, "
            f"avg_approx_tokens={bucket['approx_tokens'] / rows:.1f}"
        )

    print("\nBy source dataset:")
    for dataset, rows in sorted(by_dataset.items()):
        print(f"{dataset}: rows={rows}")


if __name__ == "__main__":
    main()

