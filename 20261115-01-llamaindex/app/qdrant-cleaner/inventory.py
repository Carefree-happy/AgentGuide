
import json
import uuid
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter

from qdrant_client import QdrantClient


# ============================================================
# 1. 配置
# ============================================================

QDRANT_URL = "http://127.0.0.1:6333"
COLLECTION_NAME = "rag_docs"

# 每次从 Qdrant 读取多少条
SCROLL_BATCH_SIZE = 256

# 扫描结果保存位置
BASE_DIR = Path(__file__).resolve().parent
SCANS_DIR = BASE_DIR / "scans"


# ============================================================
# 2. 通用函数
# ============================================================

def now_iso():
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, data: dict):
    """原子写入 JSON，避免中途写入造成文件损坏。"""
    temp_path = path.with_suffix(path.suffix + ".tmp")

    with temp_path.open("w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2,
            default=str
        )

    temp_path.replace(path)


def identify_point_id(point_id):
    """
    保留 Point ID 原始类型，并识别 UUID 版本。
    不把整数 ID 强行转换成字符串。
    """

    if isinstance(point_id, int) and not isinstance(point_id, bool):
        return {
            "id_type": "integer",
            "uuid_version": None
        }

    if isinstance(point_id, str):
        try:
            parsed = uuid.UUID(point_id)

            return {
                "id_type": "uuid",
                "uuid_version": parsed.version
            }

        except (ValueError, AttributeError):
            return {
                "id_type": "string",
                "uuid_version": None
            }

    return {
        "id_type": type(point_id).__name__,
        "uuid_version": None
    }


def text_fingerprint(payload):
    """只计算文本指纹，不把文本内容打印到终端。"""
    text = payload.get("text")

    if not isinstance(text, str):
        return None

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def safe_counter_value(value):
    """将统计字段转换为可计数的字符串。"""
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return str(value)

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        default=str
    )


# ============================================================
# 3. 统计器
# ============================================================

class InventoryStats:

    def __init__(self):
        self.total = 0

        self.id_types = Counter()
        self.uuid_versions = Counter()

        self.payload_field_counts = Counter()

        self.sources = Counter()
        self.doc_md5s = Counter()

        self.chunk_versions = Counter()
        self.embedding_versions = Counter()

        self.text_fingerprints = Counter()

        self.third_write_candidates = 0
        self.third_write_strong_candidates = 0

    def add(self, point):
        self.total += 1

        point_id = point.id
        payload = point.payload or {}

        id_info = identify_point_id(point_id)

        self.id_types[id_info["id_type"]] += 1

        if id_info["uuid_version"] is not None:
            self.uuid_versions[
                str(id_info["uuid_version"])
            ] += 1

        # 统计 Payload 字段覆盖数量
        for key in payload:
            self.payload_field_counts[key] += 1

        # 第一次、第二次写入可能存在的 source
        source = safe_counter_value(payload.get("source"))

        if source is not None:
            self.sources[source] += 1

        # 第三次写入特征字段
        doc_md5 = safe_counter_value(payload.get("doc_md5"))

        if doc_md5 is not None:
            self.doc_md5s[doc_md5] += 1

        chunk_version = safe_counter_value(
            payload.get("chunk_version")
        )

        if chunk_version is not None:
            self.chunk_versions[chunk_version] += 1

        embedding_version = safe_counter_value(
            payload.get("embedding_model_version")
        )

        if embedding_version is not None:
            self.embedding_versions[embedding_version] += 1

        # UUID + 第三次写入元数据：候选识别
        is_uuid_v5 = (
            id_info["id_type"] == "uuid"
            and id_info["uuid_version"] == 5
        )

        has_third_metadata = all(
            key in payload
            for key in (
                "doc_md5",
                "chunk_index",
                "chunk_version",
                "embedding_model_version",
                "_key"
            )
        )

        if is_uuid_v5 and has_third_metadata:
            self.third_write_candidates += 1

            # 再检查字段是否有有效值
            if all(payload.get(key) is not None for key in (
                "doc_md5",
                "chunk_index",
                "chunk_version",
                "embedding_model_version",
                "_key"
            )):
                self.third_write_strong_candidates += 1

        fingerprint = text_fingerprint(payload)

        if fingerprint:
            self.text_fingerprints[fingerprint] += 1

    def report(self):
        duplicate_text_groups = {
            fingerprint: count
            for fingerprint, count in self.text_fingerprints.items()
            if count > 1
        }

        return {
            "total_points": self.total,

            "id_types": dict(self.id_types),

            "uuid_versions": dict(self.uuid_versions),

            "payload_field_counts": dict(
                self.payload_field_counts
            ),

            "source_distribution": dict(self.sources),

            "doc_md5_distribution": dict(self.doc_md5s),

            "chunk_version_distribution": dict(
                self.chunk_versions
            ),

            "embedding_model_version_distribution": dict(
                self.embedding_versions
            ),

            "third_write_uuid_v5_candidates": (
                self.third_write_candidates
            ),

            "third_write_strong_candidates": (
                self.third_write_strong_candidates
            ),

            "text_duplicate_group_count": len(
                duplicate_text_groups
            ),

            "text_duplicate_point_count": sum(
                duplicate_text_groups.values()
            )
        }


# ============================================================
# 4. Inventory Scanner
# ============================================================

def run_inventory():

    scan_id = datetime.now().strftime(
        "scan_%Y%m%d_%H%M%S"
    )

    scan_dir = SCANS_DIR / scan_id
    scan_dir.mkdir(parents=True, exist_ok=False)

    points_file = scan_dir / "points.jsonl"
    manifest_file = scan_dir / "manifest.json"

    started_at = now_iso()

    manifest = {
        "scan_id": scan_id,
        "collection": COLLECTION_NAME,
        "qdrant_url": QDRANT_URL,
        "scan_status": "scanning",
        "started_at": started_at,
        "completed_at": None,
        "scroll_batch_size": SCROLL_BATCH_SIZE,
        "total_scanned": 0,
        "points_file": str(points_file.relative_to(BASE_DIR)),
        "statistics": {},
        "error": None
    }

    # 先落盘，便于识别未完成的扫描
    atomic_write_json(manifest_file, manifest)

    stats = InventoryStats()
    client = None

    try:
        client = QdrantClient(
            url=QDRANT_URL,
            timeout=30
        )

        # ----------------------------------------------------
        # 读取 Collection 基本信息
        # ----------------------------------------------------

        collection_info = client.get_collection(
            collection_name=COLLECTION_NAME
        )

        manifest["collection_info"] = {
            "status": str(collection_info.status),
            "optimizer_status": str(
                collection_info.optimizer_status
            ),
            "points_count": collection_info.points_count,
            "indexed_vectors_count": (
                collection_info.indexed_vectors_count
            ),
            "segments_count": collection_info.segments_count
        }

        offset = None
        page_number = 0

        # ----------------------------------------------------
        # Scroll 全量分页
        # ----------------------------------------------------

        with points_file.open(
            "w",
            encoding="utf-8"
        ) as output:

            while True:

                points, next_offset = client.scroll(
                    collection_name=COLLECTION_NAME,
                    offset=offset,
                    limit=SCROLL_BATCH_SIZE,
                    with_payload=True,
                    with_vectors=False
                )

                if not points:
                    break

                for point in points:

                    stats.add(point)

                    id_info = identify_point_id(point.id)

                    record = {
                        "id": point.id,
                        "id_type": id_info["id_type"],
                        "uuid_version": id_info["uuid_version"],
                        "payload": point.payload or {}
                    }

                    output.write(
                        json.dumps(
                            record,
                            ensure_ascii=False,
                            default=str
                        ) + "\n"
                    )

                # 每页写完立即 flush
                output.flush()

                page_number += 1

                print(
                    f"[SCAN] page={page_number}, "
                    f"page_points={len(points)}, "
                    f"total={stats.total}"
                )

                if next_offset is None:
                    break

                offset = next_offset

        # ----------------------------------------------------
        # 扫描完成
        # ----------------------------------------------------

        manifest["scan_status"] = "completed"
        manifest["completed_at"] = now_iso()
        manifest["total_scanned"] = stats.total
        manifest["page_count"] = page_number
        manifest["statistics"] = stats.report()

        expected_count = collection_info.points_count

        manifest["count_check"] = {
            "collection_points_count": expected_count,
            "scanned_points_count": stats.total,
            "matched": expected_count == stats.total
        }

        atomic_write_json(manifest_file, manifest)

        print("\n========== Inventory 完成 ==========")

        print(f"Scan ID: {scan_id}")
        print(f"Collection: {COLLECTION_NAME}")
        print(f"扫描数量: {stats.total}")
        print(f"扫描页数: {page_number}")

        print("\nID 类型分布：")
        print(json.dumps(
            dict(stats.id_types),
            ensure_ascii=False,
            indent=2
        ))

        print("\n第三次写入候选数量：")
        print(stats.third_write_candidates)

        print("\n第三次写入强候选数量：")
        print(stats.third_write_strong_candidates)

        print("\n结果文件：")
        print(f"明细: {points_file}")
        print(f"报告: {manifest_file}")

        if not manifest["count_check"]["matched"]:
            print(
                "\n[WARNING] Collection 当前数量与扫描数量不一致，"
                "请检查扫描期间是否有并发写入或删除。"
            )

        return manifest

    except Exception as exc:

        manifest["scan_status"] = "failed"
        manifest["completed_at"] = now_iso()
        manifest["total_scanned"] = stats.total
        manifest["statistics"] = stats.report()
        manifest["error"] = repr(exc)

        atomic_write_json(manifest_file, manifest)

        print("\n[ERROR] Inventory 扫描失败")
        print(repr(exc))
        print(f"已扫描数量: {stats.total}")
        print(f"部分结果: {points_file}")
        print(f"扫描状态: {manifest_file}")

        raise

    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    run_inventory()
# uv run python -m app.qdrant-cleaner.inventory