
import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import PointIdsList


# ============================================================
# 1. 配置
# ============================================================

QDRANT_URL = "http://127.0.0.1:6333"
COLLECTION_NAME = "rag_docs"

SCAN_ID = "scan_20261208_024200"
PLAN_ID = "plan_20261208_025654"

BATCH_SIZE = 100

EXPECTED_DELETE_COUNTS = {
    1: 345,
    2: 335,
}

EXPECTED_PROTECTED_COUNT = 335
EXPECTED_DELETE_TOTAL = 680

BASE_DIR = Path(__file__).resolve().parent

SCAN_DIR = BASE_DIR / "scans" / SCAN_ID
PLAN_FILE = SCAN_DIR / "review" / "plan.json"

PROTECTED_FILE = (
    SCAN_DIR / "classified" / "batch_3.jsonl"
)

BACKUP_DIR = BASE_DIR / "backups" / PLAN_ID
BACKUP_FILE = BACKUP_DIR / "points.jsonl"
BACKUP_MANIFEST = BACKUP_DIR / "manifest.json"

EXECUTION_DIR = BASE_DIR / "executions" / PLAN_ID
EXECUTION_FILE = EXECUTION_DIR / "execution.json"
FINAL_REPORT = EXECUTION_DIR / "final_verification.json"


# ============================================================
# 2. 通用函数
# ============================================================

def now_iso():
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    temp = path.with_suffix(path.suffix + ".tmp")

    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()

    temp.replace(path)


def point_key(point_id):
    if isinstance(point_id, bool):
        raise ValueError("不允许 bool 类型的 Point ID")

    if isinstance(point_id, int):
        return f"integer:{point_id}"

    if isinstance(point_id, str):
        return f"string:{point_id}"

    raise ValueError(f"不支持的 Point ID 类型：{type(point_id)}")


def payload_fingerprint(payload):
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


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path):
    records = []

    with path.open("r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            if not line.strip():
                continue

            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{path} 第 {line_number} 行 JSON 格式错误"
                ) from exc

    return records


# ============================================================
# 3. 加载并验证计划、备份、保护集合
# ============================================================

def load_sources():

    plan = read_json(PLAN_FILE)
    backup_manifest = read_json(BACKUP_MANIFEST)

    if plan.get("plan_id") != PLAN_ID:
        raise ValueError("Plan ID 不匹配")

    if plan.get("scan_id") != SCAN_ID:
        raise ValueError("Scan ID 不匹配")

    if plan.get("collection") != COLLECTION_NAME:
        raise ValueError("Collection 不匹配")

    if plan.get("status") != "pending_review":
        raise ValueError("Plan 状态异常")

    if plan.get("execution_enabled") is not False:
        raise ValueError("Plan execution_enabled 状态异常")

    if plan.get("total_delete_candidates") != EXPECTED_DELETE_TOTAL:
        raise ValueError("计划删除总数不是 680")

    if len(plan.get("points", [])) != EXPECTED_DELETE_TOTAL:
        raise ValueError("计划 Point 数量不是 680")

    protected_info = plan.get("protected_batch") or {}

    if (
        protected_info.get("batch") != 3
        or protected_info.get("count") != EXPECTED_PROTECTED_COUNT
        or protected_info.get("included_in_plan") is not False
    ):
        raise ValueError("第三批保护信息异常")

    if backup_manifest.get("backup_status") != "verified":
        raise ValueError("备份没有通过验证")

    if backup_manifest.get("plan_id") != PLAN_ID:
        raise ValueError("备份对应的 Plan ID 不匹配")

    if backup_manifest.get("collection") != COLLECTION_NAME:
        raise ValueError("备份 Collection 不匹配")

    if backup_manifest.get("vectors_included") is not False:
        raise ValueError("备份向量配置与预期不一致")

    if backup_manifest.get("verified_points") != EXPECTED_DELETE_TOTAL:
        raise ValueError("备份验证数量不是 680")

    # --------------------------------------------------------
    # 删除计划
    # --------------------------------------------------------

    delete_points = {}
    batch_counts = Counter()

    for item in plan["points"]:

        key = point_key(item["id"])

        if key in delete_points:
            raise ValueError(f"计划中存在重复 ID：{key}")

        if item.get("id_type") != "integer":
            raise ValueError(f"删除目标 ID 类型异常：{key}")

        batch_no = item.get("batch")

        if batch_no not in (1, 2):
            raise ValueError(f"计划中出现受保护批次：{key}")

        fingerprint = item.get("payload_sha256")

        if not isinstance(fingerprint, str) or len(fingerprint) != 64:
            raise ValueError(f"Payload 指纹格式异常：{key}")

        delete_points[key] = {
            "id": item["id"],
            "batch": batch_no,
            "payload_sha256": fingerprint,
        }

        batch_counts[batch_no] += 1

    if dict(batch_counts) != EXPECTED_DELETE_COUNTS:
        raise ValueError(f"计划批次数量异常：{dict(batch_counts)}")

    # --------------------------------------------------------
    # 备份文件
    # --------------------------------------------------------

    backup_points = {}

    for record in read_jsonl(BACKUP_FILE):

        key = point_key(record["id"])

        if key in backup_points:
            raise ValueError(f"备份文件出现重复 ID：{key}")

        actual = payload_fingerprint(record.get("payload"))

        if actual != record.get("payload_sha256"):
            raise ValueError(f"备份文件指纹错误：{key}")

        expected = delete_points.get(key)

        if expected is None:
            raise ValueError(f"备份中出现计划之外的 ID：{key}")

        if actual != expected["payload_sha256"]:
            raise ValueError(f"备份与计划指纹不一致：{key}")

        if record.get("batch") != expected["batch"]:
            raise ValueError(f"备份批次与计划不一致：{key}")

        backup_points[key] = record

    if set(backup_points) != set(delete_points):
        raise ValueError("备份 ID 集合与删除计划不一致")

    # --------------------------------------------------------
    # 第三批保护集合
    # --------------------------------------------------------

    protected_points = {}

    for record in read_jsonl(PROTECTED_FILE):

        key = point_key(record["id"])

        if key in protected_points:
            raise ValueError(f"第三批出现重复 ID：{key}")

        if record.get("id_type") != "uuid":
            raise ValueError(f"第三批 ID 类型异常：{key}")

        if record.get("uuid_version") != 5:
            raise ValueError(f"第三批 UUID 版本异常：{key}")

        protected_points[key] = {
            "id": record["id"],
            "payload_sha256": payload_fingerprint(
                record.get("payload")
            ),
        }

    if len(protected_points) != EXPECTED_PROTECTED_COUNT:
        raise ValueError("第三批保护数量不是 335")

    if set(protected_points) & set(delete_points):
        raise ValueError("删除集合与保护集合存在交集")

    return delete_points, protected_points


# ============================================================
# 4. Qdrant 数据检查
# ============================================================

def retrieve_map(client, points):

    ids = [item["id"] for item in points.values()]

    retrieved = {}

    for start in range(0, len(ids), BATCH_SIZE):

        batch_ids = ids[start:start + BATCH_SIZE]

        result = client.retrieve(
            collection_name=COLLECTION_NAME,
            ids=batch_ids,
            with_payload=True,
            with_vectors=False
        )

        for point in result:
            key = point_key(point.id)

            if key in retrieved:
                raise RuntimeError(f"Retrieve 返回重复 ID：{key}")

            retrieved[key] = point

    return retrieved


def verify_present_points(client, expected_points, allow_missing=False):

    actual = retrieve_map(client, expected_points)

    missing = set(expected_points) - set(actual)

    if missing and not allow_missing:
        raise RuntimeError(
            f"发现计划之外的缺失 Point：{len(missing)} 条"
        )

    for key, point in actual.items():

        expected = expected_points[key]

        actual_hash = payload_fingerprint(point.payload)

        if actual_hash != expected["payload_sha256"]:
            raise RuntimeError(
                f"Payload 指纹不一致，停止操作：{key}"
            )

    return actual, missing


# ============================================================
# 5. 执行状态管理
# ============================================================

def load_execution():

    if not EXECUTION_FILE.exists():
        return None

    state = read_json(EXECUTION_FILE)

    if state.get("plan_id") != PLAN_ID:
        raise ValueError("执行记录 Plan ID 不匹配")

    if state.get("collection") != COLLECTION_NAME:
        raise ValueError("执行记录 Collection 不匹配")

    if state.get("batch_size") != BATCH_SIZE:
        raise ValueError("执行记录批次大小不匹配")

    return state


def create_execution(delete_points):

    ordered = list(delete_points.values())

    batches = []

    for index in range(0, len(ordered), BATCH_SIZE):

        batch_points = ordered[index:index + BATCH_SIZE]

        batches.append({
            "batch_no": len(batches) + 1,
            "point_ids": [p["id"] for p in batch_points],
            "status": "pending",
            "attempts": 0,
            "started_at": None,
            "completed_at": None,
            "error": None,
        })

    return {
        "plan_id": PLAN_ID,
        "collection": COLLECTION_NAME,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "status": "prepared",
        "batch_size": BATCH_SIZE,
        "total_points": EXPECTED_DELETE_TOTAL,
        "completed_points": 0,
        "batches": batches,
    }


def save_execution(state):
    state["updated_at"] = now_iso()
    atomic_write_json(EXECUTION_FILE, state)


# ============================================================
# 6. Dry Run
# ============================================================

def dry_run(client, delete_points, protected_points):

    print("\n========== Dry Run 预检查 ==========")

    delete_actual, delete_missing = verify_present_points(
        client,
        delete_points,
        allow_missing=False
    )

    protected_actual, protected_missing = verify_present_points(
        client,
        protected_points,
        allow_missing=False
    )

    print(f"删除目标：{len(delete_points)}")
    print(f"第一批：{EXPECTED_DELETE_COUNTS[1]}")
    print(f"第二批：{EXPECTED_DELETE_COUNTS[2]}")
    print(f"保护目标：{len(protected_points)}")
    print(f"删除目标当前存在：{len(delete_actual)}")
    print(f"保护目标当前存在：{len(protected_actual)}")

    print("\n[PASS] 删除目标 Payload 指纹全部一致")
    print("[PASS] 第三批 Payload 指纹全部一致")
    print("[PASS] 删除集合与保护集合没有交集")
    print("[SAFE] Dry Run 不会删除任何数据")

    return True


# ============================================================
# 7. 正式删除
# ============================================================

def execute_delete(client, delete_points, protected_points):

    state = load_execution()

    if state is None:

        # 首次执行必须确认全部目标仍然存在
        verify_present_points(
            client,
            delete_points,
            allow_missing=False
        )

        state = create_execution(delete_points)
        save_execution(state)

    else:
        print("\n[RESUME] 检测到已有执行记录，检查远端状态")

    # 第三批在每次启动时都必须完整存在
    verify_present_points(
        client,
        protected_points,
        allow_missing=False
    )

    state["status"] = "executing"
    save_execution(state)

    delete_lookup = {
        point_key(point_id): delete_points[point_key(point_id)]
        for batch in state["batches"]
        for point_id in batch["point_ids"]
    }

    for batch in state["batches"]:

        batch_no = batch["batch_no"]
        batch_ids = batch["point_ids"]

        batch_map = {
            point_key(point_id): delete_lookup[point_key(point_id)]
            for point_id in batch_ids
        }

        print(
            f"\n[DELETE] Batch {batch_no} "
            f"({len(batch_ids)} points)"
        )

        current, missing = verify_present_points(
            client,
            batch_map,
            allow_missing=batch["status"] != "pending"
        )

        # 已完成批次必须仍然全部不存在
        if batch["status"] == "completed":

            if current:
                raise RuntimeError(
                    f"已完成批次 {batch_no} 又出现 Point，停止"
                )

            print(f"[SKIP] Batch {batch_no} 已验证完成")
            continue

        # pending 状态下不允许出现意外缺失
        if batch["status"] == "pending" and missing:
            raise RuntimeError(
                f"待执行批次 {batch_no} 出现缺失 ID，停止"
            )

        batch["status"] = "deleting"
        batch["started_at"] = batch["started_at"] or now_iso()
        batch["attempts"] += 1
        batch["error"] = None
        save_execution(state)

        try:
            if current:

                ids_to_delete = [
                    point.id for point in current.values()
                ]

                client.delete(
                    collection_name=COLLECTION_NAME,
                    points_selector=PointIdsList(
                        points=ids_to_delete
                    ),
                    wait=True
                )

            # 无论请求是否正常返回，均以远端实际状态为准
            remaining, _ = verify_present_points(
                client,
                batch_map,
                allow_missing=True
            )

            if remaining:
                raise RuntimeError(
                    f"删除后仍有 {len(remaining)} 条 Point 存在"
                )

            batch["status"] = "completed"
            batch["completed_at"] = now_iso()

            state["completed_points"] = sum(
                len(b["point_ids"])
                for b in state["batches"]
                if b["status"] == "completed"
            )

            save_execution(state)

            print(
                f"[PASS] Batch {batch_no} "
                f"已删除并验证"
            )

        except Exception as exc:

            batch["status"] = "uncertain"
            batch["error"] = repr(exc)

            state["status"] = "interrupted"
            save_execution(state)

            print(f"[ERROR] Batch {batch_no} 状态不确定")
            print(repr(exc))
            print("请检查 Qdrant 和 execution.json，再恢复执行")

            raise

    state["status"] = "deletion_completed"
    state["completed_at"] = now_iso()
    save_execution(state)

    print("\n[PASS] 所有 680 条删除目标均已验证不存在")


# ============================================================
# 8. 全量最终验收
# ============================================================

def full_collection_scan(client):

    points = {}
    offset = None

    while True:

        page, next_offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        for point in page:

            key = point_key(point.id)

            if key in points:
                raise RuntimeError(f"全量扫描发现重复 ID：{key}")

            points[key] = {
                "id": point.id,
                "payload_sha256": payload_fingerprint(
                    point.payload
                )
            }

        print(f"[VERIFY SCAN] 已扫描 {len(points)} 条")

        if next_offset is None:
            break

        offset = next_offset

    return points


def final_verify(client, delete_points, protected_points):

    print("\n========== 最终全量验收 ==========")

    actual = full_collection_scan(client)

    delete_keys = set(delete_points)
    protected_keys = set(protected_points)
    actual_keys = set(actual)

    deleted_remaining = actual_keys & delete_keys
    protected_missing = protected_keys - actual_keys

    unexpected = actual_keys - protected_keys

    protected_fingerprint_errors = []

    for key in protected_keys & actual_keys:

        if (
            actual[key]["payload_sha256"]
            != protected_points[key]["payload_sha256"]
        ):
            protected_fingerprint_errors.append(key)

    report = {
        "plan_id": PLAN_ID,
        "collection": COLLECTION_NAME,
        "verified_at": now_iso(),
        "status": "verified",
        "expected_before": 1015,
        "expected_deleted": EXPECTED_DELETE_TOTAL,
        "expected_remaining": EXPECTED_PROTECTED_COUNT,
        "actual_remaining": len(actual),
        "deleted_points_missing": len(deleted_remaining) == 0,
        "protected_batch_intact": len(protected_missing) == 0,
        "unexpected_points": len(unexpected),
        "protected_fingerprint_errors": len(
            protected_fingerprint_errors
        ),
        "actual_batch_counts": {
            "batch_1": len(actual_keys & set(
                key for key, item in delete_points.items()
                if item["batch"] == 1
            )),
            "batch_2": len(actual_keys & set(
                key for key, item in delete_points.items()
                if item["batch"] == 2
            )),
            "batch_3": len(actual_keys & protected_keys),
        },
        "errors": {
            "deleted_points_remaining": sorted(deleted_remaining),
            "protected_points_missing": sorted(protected_missing),
            "unexpected_points": sorted(unexpected),
            "protected_fingerprint_errors": sorted(
                protected_fingerprint_errors
            ),
        }
    }

    success = (
        len(actual) == EXPECTED_PROTECTED_COUNT
        and not deleted_remaining
        and not protected_missing
        and not unexpected
        and not protected_fingerprint_errors
    )

    report["status"] = (
        "verified" if success else "verification_failed"
    )

    atomic_write_json(FINAL_REPORT, report)

    if success:

        print("\n[SUCCESS] 全量验收通过")
        print("删除前：1015")
        print("删除：680")
        print("剩余：335")
        print("第一批：0")
        print("第二批：0")
        print("第三批：335")
        print("Payload 指纹：全部一致")

    else:

        print("\n[FAILED] 全量验收未通过")
        print(f"实际剩余：{len(actual)}")
        print(f"删除目标仍存在：{len(deleted_remaining)}")
        print(f"保护目标缺失：{len(protected_missing)}")
        print(f"意外数据：{len(unexpected)}")
        print(
            f"保护数据指纹错误："
            f"{len(protected_fingerprint_errors)}"
        )

    print(f"验收报告：{FINAL_REPORT}")

    return success


# ============================================================
# 9. 主入口
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Qdrant 安全批量删除工具"
    )

    mode_group = parser.add_mutually_exclusive_group()

    mode_group.add_argument(
        "--execute",
        action="store_true",
        help="正式执行删除"
    )

    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="仅检查，不执行删除"
    )

    parser.add_argument(
        "--confirm",
        default="",
        help="正式删除确认口令"
    )

    args = parser.parse_args()

    # 正式执行必须提供正确口令
    if args.execute:
        if args.confirm != "DELETE rag_docs 680":
            parser.error(
                "正式删除需要：--execute --confirm 'DELETE rag_docs 680'"
            )

    # 非正式执行不允许携带确认口令
    elif args.confirm:
        parser.error("--confirm 只能与 --execute 一起使用")

    EXECUTION_DIR.mkdir(parents=True, exist_ok=True)

    delete_points, protected_points = load_sources()

    client = QdrantClient(
        url=QDRANT_URL,
        timeout=60
    )

    try:

        # 每次启动都先执行预检查
        dry_run(
            client,
            delete_points,
            protected_points
        )

        if not args.execute:
            return

        print("\n========== 正式删除 ==========")

        execute_delete(
            client,
            delete_points,
            protected_points
        )

        # 删除结束后进行全量验收
        success = final_verify(
            client,
            delete_points,
            protected_points
        )

        if not success:
            raise SystemExit(
                "删除操作结束，但全量验收失败。"
                "请检查 final_verification.json"
            )

    finally:
        client.close()


if __name__ == "__main__":
    main()
# uv run python -m app.qdrant-cleaner.deleter --dry-run