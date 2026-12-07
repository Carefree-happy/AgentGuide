
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter

from qdrant_client import QdrantClient


# ============================================================
# 1. 配置
# ============================================================

QDRANT_URL = "http://127.0.0.1:6333"
COLLECTION_NAME = "rag_docs"

SCAN_ID = "scan_20261208_024200"
PLAN_ID = "plan_20261208_025654"

RETRIEVE_BATCH_SIZE = 100

BASE_DIR = Path(__file__).resolve().parent
SCAN_DIR = BASE_DIR / "scans" / SCAN_ID

PLAN_FILE = SCAN_DIR / "review" / "plan.json"

BACKUP_DIR = BASE_DIR / "backups" / PLAN_ID
BACKUP_FILE = BACKUP_DIR / "points.jsonl"
MANIFEST_FILE = BACKUP_DIR / "manifest.json"

EXPECTED_BATCH_COUNTS = {
    1: 345,
    2: 335,
}

EXPECTED_TOTAL = sum(EXPECTED_BATCH_COUNTS.values())


# ============================================================
# 2. 通用函数
# ============================================================

def now_iso():
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, data: dict):
    temp_path = path.with_suffix(path.suffix + ".tmp")

    with temp_path.open("w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2
        )
        f.flush()

    temp_path.replace(path)


def point_key(point_id):
    """保留 Point ID 原始类型。"""

    if isinstance(point_id, bool):
        raise ValueError("不允许 bool 类型的 Point ID")

    if isinstance(point_id, int):
        return f"integer:{point_id}"

    if isinstance(point_id, str):
        return f"string:{point_id}"

    raise ValueError(
        f"不支持的 Point ID 类型：{type(point_id)}"
    )


def payload_fingerprint(payload):
    """
    必须与 review_batches.py 中的指纹算法完全一致。
    """

    raw = json.dumps(
        payload or {},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


# ============================================================
# 3. 删除计划校验
# ============================================================

def load_and_validate_plan():

    if not PLAN_FILE.exists():
        raise FileNotFoundError(
            f"删除计划不存在：{PLAN_FILE}"
        )

    plan = json.loads(
        PLAN_FILE.read_text(encoding="utf-8")
    )

    if plan.get("plan_id") != PLAN_ID:
        raise ValueError("Plan ID 不匹配")

    if plan.get("scan_id") != SCAN_ID:
        raise ValueError("Scan ID 不匹配")

    if plan.get("collection") != COLLECTION_NAME:
        raise ValueError("Collection 不匹配")

    if plan.get("execution_enabled") is not False:
        raise ValueError(
            "计划执行状态异常，停止备份"
        )

    if plan.get("status") != "pending_review":
        raise ValueError(
            "计划状态不是 pending_review，停止备份"
        )

    if plan.get("total_delete_candidates") != EXPECTED_TOTAL:
        raise ValueError("删除候选总数不是预期的 680 条")

    points = plan.get("points")

    if not isinstance(points, list):
        raise ValueError("plan.points 格式错误")

    if len(points) != EXPECTED_TOTAL:
        raise ValueError("plan.points 实际数量不是 680 条")

    counts = Counter()
    seen_ids = set()

    for item in points:

        point_id = item.get("id")
        batch_no = item.get("batch")

        key = point_key(point_id)

        if key in seen_ids:
            raise ValueError(f"计划中出现重复 ID：{key}")

        seen_ids.add(key)

        if batch_no not in (1, 2):
            raise ValueError(
                f"发现不允许删除的批次：{batch_no}"
            )

        if item.get("id_type") != "integer":
            raise ValueError(
                f"发现非整数 ID：{point_id}"
            )

        if not isinstance(item.get("payload_sha256"), str):
            raise ValueError(
                f"缺少 Payload 指纹：{point_id}"
            )

        counts[batch_no] += 1

    if dict(counts) != EXPECTED_BATCH_COUNTS:
        raise ValueError(
            f"批次数量不匹配：{dict(counts)}"
        )

    protected = plan.get("protected_batch") or {}

    if (
        protected.get("batch") != 3
        or protected.get("count") != 335
        or protected.get("included_in_plan") is not False
    ):
        raise ValueError("第三批保护信息异常")

    return plan


# ============================================================
# 4. 备份执行
# ============================================================

def run_backup():

    # 不覆盖已有备份，避免误覆盖历史文件
    if BACKUP_DIR.exists():
        raise FileExistsError(
            f"备份目录已经存在：{BACKUP_DIR}\n"
            "为保护已有备份，本程序拒绝覆盖。"
        )

    plan = load_and_validate_plan()

    BACKUP_DIR.mkdir(
        parents=True,
        exist_ok=False
    )

    temp_backup_file = BACKUP_FILE.with_suffix(
        ".jsonl.tmp"
    )

    manifest = {
        "backup_id": PLAN_ID,
        "plan_id": PLAN_ID,
        "scan_id": SCAN_ID,
        "collection": COLLECTION_NAME,
        "created_at": now_iso(),
        "backup_status": "backing_up",
        "backup_scope": "point_id_and_full_payload",
        "vectors_included": False,
        "expected_points": EXPECTED_TOTAL,
        "backed_up_points": 0,
        "verified_points": 0,
        "batch_counts": {
            "batch_1": 0,
            "batch_2": 0
        },
        "backup_file": str(BACKUP_FILE),
        "error": None
    }

    atomic_write_json(MANIFEST_FILE, manifest)

    client = None

    try:
        client = QdrantClient(
            url=QDRANT_URL,
            timeout=60
        )

        # ----------------------------------------------------
        # Collection 基本检查
        # ----------------------------------------------------

        collection_info = client.get_collection(
            collection_name=COLLECTION_NAME
        )

        manifest["collection_info_before"] = {
            "points_count": collection_info.points_count,
            "status": str(collection_info.status)
        }

        plan_points = plan["points"]

        expected_by_key = {
            point_key(item["id"]): item
            for item in plan_points
        }

        # ----------------------------------------------------
        # 分批 Retrieve + 指纹校验 + 备份
        # ----------------------------------------------------

        with temp_backup_file.open(
            "w",
            encoding="utf-8"
        ) as output:

            for start in range(
                0,
                len(plan_points),
                RETRIEVE_BATCH_SIZE
            ):

                batch = plan_points[
                    start:start + RETRIEVE_BATCH_SIZE
                ]

                requested_ids = [
                    item["id"] for item in batch
                ]

                retrieved = client.retrieve(
                    collection_name=COLLECTION_NAME,
                    ids=requested_ids,
                    with_payload=True,
                    with_vectors=False
                )

                retrieved_by_key = {
                    point_key(point.id): point
                    for point in retrieved
                }

                # 每一批都必须完整返回
                if len(retrieved_by_key) != len(batch):
                    raise RuntimeError(
                        f"Retrieve 数量不匹配："
                        f"期望 {len(batch)}，"
                        f"实际 {len(retrieved_by_key)}"
                    )

                for item in batch:

                    key = point_key(item["id"])
                    point = retrieved_by_key.get(key)

                    if point is None:
                        raise RuntimeError(
                            f"Qdrant 中找不到计划 Point：{key}"
                        )

                    payload = point.payload or {}

                    actual_fingerprint = payload_fingerprint(
                        payload
                    )

                    expected_fingerprint = item[
                        "payload_sha256"
                    ]

                    if actual_fingerprint != expected_fingerprint:
                        raise RuntimeError(
                            f"Payload 指纹不一致，停止备份：{key}"
                        )

                    # 再次核对批次范围
                    if item["batch"] not in (1, 2):
                        raise RuntimeError(
                            f"发现第三批或未知批次：{key}"
                        )

                    backup_record = {
                        "id": point.id,
                        "id_type": item["id_type"],
                        "batch": item["batch"],
                        "payload": payload,
                        "payload_sha256": actual_fingerprint
                    }

                    output.write(
                        json.dumps(
                            backup_record,
                            ensure_ascii=False
                        ) + "\n"
                    )

                    manifest["backed_up_points"] += 1
                    manifest["batch_counts"][
                        f"batch_{item['batch']}"
                    ] += 1

                output.flush()

                print(
                    f"[BACKUP] "
                    f"{manifest['backed_up_points']}/"
                    f"{EXPECTED_TOTAL}"
                )

        # ----------------------------------------------------
        # 备份文件完整性验证
        # ----------------------------------------------------

        backup_count = 0
        verified_batch_counts = Counter()
        verified_ids = set()

        with temp_backup_file.open(
            "r",
            encoding="utf-8"
        ) as source:

            for line_number, line in enumerate(source, 1):

                if not line.strip():
                    continue

                record = json.loads(line)

                key = point_key(record["id"])

                if key in verified_ids:
                    raise RuntimeError(
                        f"备份文件出现重复 ID：{key}"
                    )

                verified_ids.add(key)

                actual = payload_fingerprint(
                    record.get("payload")
                )

                if actual != record.get("payload_sha256"):
                    raise RuntimeError(
                        f"备份文件指纹校验失败：第 {line_number} 行"
                    )

                expected_item = expected_by_key.get(key)

                if expected_item is None:
                    raise RuntimeError(
                        f"备份文件出现计划之外的 ID：{key}"
                    )

                if record["batch"] != expected_item["batch"]:
                    raise RuntimeError(
                        f"备份批次不匹配：{key}"
                    )

                if actual != expected_item["payload_sha256"]:
                    raise RuntimeError(
                        f"备份与原计划指纹不一致：{key}"
                    )

                verified_batch_counts[
                    record["batch"]
                ] += 1

                backup_count += 1

        if backup_count != EXPECTED_TOTAL:
            raise RuntimeError(
                f"备份数量错误：{backup_count}"
            )

        if dict(verified_batch_counts) != EXPECTED_BATCH_COUNTS:
            raise RuntimeError(
                "备份批次统计不匹配"
            )

        # 所有验证通过后才发布正式备份文件
        temp_backup_file.replace(BACKUP_FILE)

        manifest["backup_status"] = "verified"
        manifest["completed_at"] = now_iso()
        manifest["verified_points"] = backup_count
        manifest["verified_batch_counts"] = {
            f"batch_{k}": v
            for k, v in verified_batch_counts.items()
        }

        atomic_write_json(MANIFEST_FILE, manifest)

        print("\n========== 备份完成 ==========")
        print(f"备份数量：{backup_count}")
        print(f"第一批：{verified_batch_counts[1]}")
        print(f"第二批：{verified_batch_counts[2]}")
        print(f"第三批：未备份、未修改")
        print(f"备份文件：{BACKUP_FILE}")
        print(f"备份报告：{MANIFEST_FILE}")
        print("\n[SAFE] 备份已验证，但尚未执行任何删除。")

        return manifest

    except Exception as exc:

        manifest["backup_status"] = "failed"
        manifest["completed_at"] = now_iso()
        manifest["error"] = repr(exc)

        atomic_write_json(MANIFEST_FILE, manifest)

        print("\n[ERROR] 备份失败，禁止进入删除阶段")
        print(repr(exc))
        print(f"已读取数量：{manifest['backed_up_points']}")
        print(f"临时文件：{temp_backup_file}")
        print(f"备份报告：{MANIFEST_FILE}")

        raise

    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    run_backup()
# uv run python -m app.qdrant-cleaner.backup