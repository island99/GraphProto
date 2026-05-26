from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Mock GraphWire eval runner. It does not call any model endpoint; "
            "it only writes deterministic placeholder predictions so the "
            "evaluation pipeline can be tested in public."
        )
    )
    parser.add_argument("--dataset", default="data/eval/graphwire_eval.jsonl")
    parser.add_argument("--out", default="data/eval/qwen_predictions.mock.jsonl")
    parser.add_argument("--limit", type=int, default=0, help="Optional max rows to run. 0 means all rows.")
    parser.add_argument(
        "--mode",
        choices=["oracle", "empty"],
        default="oracle",
        help=(
            "oracle writes the dataset answer/expected graph as a fake prediction; "
            "empty writes blank predictions. Both modes are offline mocks."
        ),
    )
    args = parser.parse_args()

    rows = list(read_jsonl(Path(args.dataset)))
    if args.limit:
        rows = rows[: args.limit]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as handle:
        for index, row in enumerate(rows, start=1):
            print(f"[mock {index}/{len(rows)}] {row['id']}", flush=True)
            prediction = "" if args.mode == "empty" else mock_prediction(row)
            handle.write(json.dumps({"id": row["id"], "prediction": prediction}, ensure_ascii=False) + "\n")

    print(f"Wrote {out_path}")
    print("This was a mock run. Put private model-calling code in scripts/run_qwen_eval.local.py.")


def read_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                yield json.loads(line)


def mock_prediction(row: dict) -> str:
    if "expected_graph" in row:
        return row["expected_graph"]
    if "answer" in row:
        return str(row["answer"])
    checks = row.get("checks", [])
    if checks:
        return " ".join(str(item) for item in checks)
    return ""


if __name__ == "__main__":
    main()
