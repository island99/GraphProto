from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", help="Evaluation JSONL path.")
    args = parser.parse_args()

    stats = defaultdict(lambda: {"rows": 0, "chars": 0, "approx_tokens": 0})
    with Path(args.dataset).open("r", encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            bucket = stats[row["graph_format"]]
            bucket["rows"] += 1
            bucket["chars"] += row["stats"]["chars"]
            bucket["approx_tokens"] += row["stats"]["approx_tokens"]

    for graph_format, bucket in sorted(stats.items()):
        rows = bucket["rows"]
        print(
            f"{graph_format}: rows={rows}, "
            f"avg_chars={bucket['chars'] / rows:.1f}, "
            f"avg_approx_tokens={bucket['approx_tokens'] / rows:.1f}"
        )


if __name__ == "__main__":
    main()

