
import json
from pathlib import Path
from collections import Counter

# ============================================================
# 配置
# ============================================================

SCAN_ID = "scan_20261208_024200"

BASE_DIR = Path(__file__).resolve().parent

SCAN_DIR = BASE_DIR / "scans" / SCAN_ID

INPUT_FILE = SCAN_DIR / "points.jsonl"

OUTPUT_DIR = SCAN_DIR / "classified"

# 暂定边界：小于等于 10 亿的整数归入第一批
# 运行后检查 ID 分布，如果第一批存在超过该值的 ID，需要调整。
FIRST_BATCH_MAX_ID = 1_000_000_000

THIRD_BATCH_FIELDS = {
    "_key",
    "doc_md5",
    "chunk_index",
    "chunk_version",
    "embedding_model_version",
}


# ============================================================
# 分类逻辑
# ============================================================

def classify(record):
    point_id = record.get("id")
    payload = record.get("payload") or {}

    # 第三批：UUID v5 + 专属元数据
    if (
        record.get("id_type") == "uuid"
        and record.get("uuid_version") == 5
        and THIRD_BATCH_FIELDS.issubset(payload.keys())
        and all(payload.get(k) is not None for k in THIRD_BATCH_FIELDS)
    ):
        return "batch_3"

    # 第一批、第二批：整数 ID
    if isinstance(point_id, int) and not isinstance(point_id, bool):

        if point_id <= FIRST_BATCH_MAX_ID:
            return "batch_1"

        return "batch_2"

    return "unclassified"


# ============================================================
# 执行分类
# ============================================================

def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_files = {
        "batch_1": OUTPUT_DIR / "batch_1.jsonl",
        "batch_2": OUTPUT_DIR / "batch_2.jsonl",
        "batch_3": OUTPUT_DIR / "batch_3.jsonl",
        "unclassified": OUTPUT_DIR / "unclassified.jsonl",
    }

    counts = Counter()
    integer_ids = []

    writers = {
        name: path.open("w", encoding="utf-8")
        for name, path in output_files.items()
    }

    try:
        with INPUT_FILE.open("r", encoding="utf-8") as source:

            for line_number, line in enumerate(source, 1):

                if not line.strip():
                    continue

                record = json.loads(line)

                category = classify(record)

                counts[category] += 1

                point_id = record.get("id")

                if isinstance(point_id, int) and not isinstance(point_id, bool):
                    integer_ids.append(point_id)

                writers[category].write(
                    json.dumps(
                        record,
                        ensure_ascii=False
                    ) + "\n"
                )

    finally:
        for writer in writers.values():
            writer.close()

    # ========================================================
    # 统计整数 ID 分布，帮助验证第一批与第二批边界
    # ========================================================

    integer_ids.sort()

    digit_distribution = Counter(
        len(str(abs(point_id)))
        for point_id in integer_ids
    )

    summary = {
        "scan_id": SCAN_ID,
        "input_file": str(INPUT_FILE),
        "classification_rule": {
            "batch_1": f"integer ID <= {FIRST_BATCH_MAX_ID}",
            "batch_2": f"integer ID > {FIRST_BATCH_MAX_ID}",
            "batch_3": "UUID v5 + all third-write payload fields",
        },
        "total_points": sum(counts.values()),
        "batch_counts": dict(counts),
        "integer_id_statistics": {
            "count": len(integer_ids),
            "min": min(integer_ids) if integer_ids else None,
            "max": max(integer_ids) if integer_ids else None,
            "digit_distribution": dict(digit_distribution),
        },
        "output_files": {
            name: str(path)
            for name, path in output_files.items()
        },
    }

    summary_file = OUTPUT_DIR / "summary.json"

    summary_file.write_text(
        json.dumps(
            summary,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n========== 分类完成 ==========")

    for name, count in counts.items():
        print(f"{name}: {count}")

    print("\n整数 ID 数值范围：")
    print(f"最小值: {summary['integer_id_statistics']['min']}")
    print(f"最大值: {summary['integer_id_statistics']['max']}")

    print("\n整数 ID 位数分布：")
    print(json.dumps(
        dict(digit_distribution),
        ensure_ascii=False,
        indent=2
    ))

    print("\n分类结果目录：")
    print(OUTPUT_DIR)

    print("\n汇总报告：")
    print(summary_file)


if __name__ == "__main__":
    main()
# uv run python -m app.qdrant-cleaner.classify_inventory