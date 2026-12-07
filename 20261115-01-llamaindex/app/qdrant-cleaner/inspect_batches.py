
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent

SCAN_DIR = (
    BASE_DIR
    / "scans"
    / "scan_20261208_024200"
    / "classified"
)


def load_points(filename):
    path = SCAN_DIR / filename

    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def inspect_batch(name, filename):

    records = load_points(filename)

    ids = [r["id"] for r in records]

    integer_ids = sorted(
        x for x in ids
        if isinstance(x, int) and not isinstance(x, bool)
    )

    unique_ids = set(integer_ids)

    gaps = []

    for a, b in zip(integer_ids, integer_ids[1:]):
        if b - a > 1:
            gaps.append({
                "from": a,
                "to": b,
                "missing_count": b - a - 1
            })

    sources = Counter(
        str((r.get("payload") or {}).get("source"))
        for r in records
    )

    payload_keys = Counter()

    for record in records:
        payload = record.get("payload") or {}

        for key in payload:
            payload_keys[key] += 1

    print(f"\n========== {name} ==========")
    print("总数量:", len(records))
    print("整数 ID 数量:", len(integer_ids))
    print("唯一 ID 数量:", len(unique_ids))

    if integer_ids:
        print("最小 ID:", min(integer_ids))
        print("最大 ID:", max(integer_ids))

    print("前 30 个 ID:", integer_ids[:30])
    print("是否全部连续:", len(gaps) == 0)

    print("连续性缺口数量:", len(gaps))
    print("前 10 个缺口:", gaps[:10])

    print("Payload 字段覆盖:")
    print(dict(payload_keys))

    print("Source 分布:")
    print(dict(sources.most_common(20)))


def main():

    inspect_batch(
        "第一批候选",
        "batch_1.jsonl"
    )

    inspect_batch(
        "第二批候选",
        "batch_2.jsonl"
    )

    inspect_batch(
        "第三批候选",
        "batch_3.jsonl"
    )


if __name__ == "__main__":
    main()
# uv run python -m app.qdrant-cleaner.inspect_batches