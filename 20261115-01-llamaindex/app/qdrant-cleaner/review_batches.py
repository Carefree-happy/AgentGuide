
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# 1. 配置
# ============================================================

SCAN_ID = "scan_20261208_024200"
COLLECTION_NAME = "rag_docs"

BASE_DIR = Path(__file__).resolve().parent
SCAN_DIR = BASE_DIR / "scans" / SCAN_ID
CLASSIFIED_DIR = SCAN_DIR / "classified"
REVIEW_DIR = SCAN_DIR / "review"

BATCH_FILES = {
    1: CLASSIFIED_DIR / "batch_1.jsonl",
    2: CLASSIFIED_DIR / "batch_2.jsonl",
    3: CLASSIFIED_DIR / "batch_3.jsonl",
}

REVIEW_FILE = REVIEW_DIR / "review.json"
PLAN_FILE = REVIEW_DIR / "plan.json"


# ============================================================
# 2. 基础函数
# ============================================================

def now_iso():
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, data: dict):
    """使用临时文件 + replace，避免写入中断破坏原文件。"""
    path.parent.mkdir(parents=True, exist_ok=True)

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


def load_jsonl(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"分类文件不存在：{path}")

    records = []

    with path.open("r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"{path.name} 第 {line_number} 行 JSON 格式错误"
                ) from exc

            if "id" not in record:
                raise ValueError(
                    f"{path.name} 第 {line_number} 行缺少 id"
                )

            records.append(record)

    return records


def point_key(point_id):
    """
    保留 ID 类型，避免整数 123 和字符串 '123' 被视为同一个 ID。
    """
    if isinstance(point_id, bool):
        raise ValueError("不支持 bool 类型的 Point ID")

    if isinstance(point_id, int):
        return f"integer:{point_id}"

    if isinstance(point_id, str):
        return f"string:{point_id}"

    raise ValueError(f"不支持的 Point ID 类型：{type(point_id)}")


def payload_fingerprint(payload):
    """对完整 Payload 计算 SHA256。"""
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
# 3. 加载三批分类结果
# ============================================================

def load_batches():
    batches = {
        batch_no: load_jsonl(path)
        for batch_no, path in BATCH_FILES.items()
    }

    # 检查 ID 是否重复
    all_keys = []

    for batch_no, records in batches.items():
        for record in records:
            all_keys.append(point_key(record["id"]))

    if len(all_keys) != len(set(all_keys)):
        raise ValueError(
            "分类文件中存在重复 Point ID，停止生成审核计划"
        )

    return batches


# ============================================================
# 4. 审核状态
# ============================================================

class Reviewer:

    def __init__(self):
        self.batches = load_batches()

        self.records_by_key = {}
        self.batch_by_key = {}

        for batch_no, records in self.batches.items():
            for record in records:
                key = point_key(record["id"])

                self.records_by_key[key] = record
                self.batch_by_key[key] = batch_no

        self.selected = set()
        self.created_at = now_iso()

        REVIEW_DIR.mkdir(parents=True, exist_ok=True)

        self.load_or_initialize_review()

    def load_or_initialize_review(self):
        if REVIEW_FILE.exists():
            data = json.loads(
                REVIEW_FILE.read_text(encoding="utf-8")
            )

            if data.get("scan_id") != SCAN_ID:
                raise ValueError("审核文件的 Scan ID 不匹配")

            if data.get("collection") != COLLECTION_NAME:
                raise ValueError("审核文件的 Collection 不匹配")

            selected = set(data.get("selected_keys", []))

            unknown = selected - set(self.records_by_key)

            if unknown:
                raise ValueError(
                    f"审核文件包含未知 ID，数量：{len(unknown)}"
                )

            protected = {
                key for key in selected
                if self.batch_by_key[key] == 3
            }

            if protected:
                raise ValueError(
                    "审核文件试图选择第三批受保护数据，停止加载"
                )

            self.selected = selected
            self.created_at = data.get(
                "created_at",
                self.created_at
            )

            print("[INFO] 已恢复之前保存的审核进度")

        else:
            # 默认第一批全部选中，第二批全部未选中
            self.selected = {
                point_key(record["id"])
                for record in self.batches[1]
            }

            self.save_review()

            print("[INFO] 已初始化审核状态")

    def save_review(self):
        data = {
            "scan_id": SCAN_ID,
            "collection": COLLECTION_NAME,
            "created_at": self.created_at,
            "updated_at": now_iso(),
            "selected_keys": sorted(self.selected),
            "selected_count": len(self.selected),
            "batch_selected_counts": {
                str(batch_no): sum(
                    1 for key in self.selected
                    if self.batch_by_key[key] == batch_no
                )
                for batch_no in (1, 2, 3)
            },
            "protected_batch": 3,
            "protected_point_count": len(self.batches[3]),
        }

        atomic_write_json(REVIEW_FILE, data)

    # --------------------------------------------------------
    # 状态展示
    # --------------------------------------------------------

    def status(self):
        print("\n========== 审核状态 ==========")

        for batch_no in (1, 2, 3):
            total = len(self.batches[batch_no])

            selected_count = sum(
                1 for key in self.selected
                if self.batch_by_key[key] == batch_no
            )

            if batch_no == 3:
                label = "第三批（受保护）"
            else:
                label = f"第 {batch_no} 批"

            print(
                f"{label}: "
                f"总数={total}, "
                f"已选中={selected_count}"
            )

        print(f"\n当前删除候选数量：{len(self.selected)}")
        print(f"审核文件：{REVIEW_FILE}")

    # --------------------------------------------------------
    # 列表展示
    # --------------------------------------------------------

    def list_records(self, batch_no, offset=0, limit=20):
        if batch_no not in (1, 2, 3):
            print("批次编号只能是 1、2、3")
            return

        records = self.batches[batch_no]

        if offset < 0 or limit <= 0:
            print("offset 必须大于等于 0，limit 必须大于 0")
            return

        selected_records = records[offset:offset + limit]

        print(
            f"\n========== 第 {batch_no} 批 "
            f"({offset} 起，显示 {len(selected_records)} 条) =========="
        )

        for record in selected_records:
            key = point_key(record["id"])
            selected = key in self.selected

            state = "已选中" if selected else "未选中"

            print(
                f"ID={record['id']} "
                f"类型={record.get('id_type')} "
                f"状态={state}"
            )

        print(f"本批总数：{len(records)}")

    # --------------------------------------------------------
    # 选择 / 排除
    # --------------------------------------------------------

    def change_selection(
        self,
        action,
        batch_no,
        mode,
        value=None,
        end_value=None
    ):
        if action not in ("select", "exclude"):
            print("操作只能是 select 或 exclude")
            return

        if batch_no not in (1, 2):
            print("第三批受到保护，不能选择或排除")
            return

        records = self.batches[batch_no]

        if mode == "all":
            targets = records

        elif mode == "id":
            target_id = value

            if batch_no == 1:
                target_id = int(target_id)
            else:
                target_id = int(target_id)

            targets = [
                record for record in records
                if record["id"] == target_id
            ]

            if not targets:
                print(f"没有找到 ID={target_id}")
                return

        elif mode == "range":
            start_id = int(value)
            end_id = int(end_value)

            if start_id > end_id:
                print("起始 ID 不能大于结束 ID")
                return

            targets = [
                record for record in records
                if isinstance(record["id"], int)
                and not isinstance(record["id"], bool)
                and start_id <= record["id"] <= end_id
            ]

        else:
            print("不支持的选择方式")
            return

        for record in targets:
            key = point_key(record["id"])

            if action == "select":
                self.selected.add(key)
            else:
                self.selected.discard(key)

        self.save_review()

        print(
            f"[SAVED] {action} 完成，"
            f"影响 {len(targets)} 条记录"
        )

        self.status()

    # --------------------------------------------------------
    # 生成删除计划
    # --------------------------------------------------------

    def generate_plan(self):
        selected_keys = sorted(self.selected)

        plan_points = []

        for key in selected_keys:
            batch_no = self.batch_by_key[key]

            # 第三批二次保护
            if batch_no == 3:
                raise RuntimeError("检测到第三批数据，禁止生成计划")

            record = self.records_by_key[key]

            plan_points.append({
                "id": record["id"],
                "id_type": record["id_type"],
                "batch": batch_no,
                "payload_sha256": payload_fingerprint(
                    record.get("payload")
                )
            })

        plan = {
            "plan_id": (
                f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            ),
            "scan_id": SCAN_ID,
            "collection": COLLECTION_NAME,
            "created_at": now_iso(),
            "status": "pending_review",
            "execution_enabled": False,
            "total_delete_candidates": len(plan_points),
            "batch_counts": {
                "batch_1": sum(
                    1 for p in plan_points if p["batch"] == 1
                ),
                "batch_2": sum(
                    1 for p in plan_points if p["batch"] == 2
                ),
            },
            "protected_batch": {
                "batch": 3,
                "count": len(self.batches[3]),
                "included_in_plan": False
            },
            "points": plan_points
        }

        atomic_write_json(PLAN_FILE, plan)

        print("\n========== 删除计划已生成 ==========")
        print(f"计划文件：{PLAN_FILE}")
        print(f"删除候选：{len(plan_points)}")
        print(f"第一批：{plan['batch_counts']['batch_1']}")
        print(f"第二批：{plan['batch_counts']['batch_2']}")
        print(f"第三批保护：{len(self.batches[3])}")
        print("\n注意：这只是本地计划，不会执行删除。")


# ============================================================
# 5. 命令行交互
# ============================================================

HELP = """
命令说明：

  status
      查看三批审核状态

  list <批次> [offset] [limit]
      查看某批数据，例如：
      list 1
      list 2 0 30
      list 2 100 30

  select <批次> all
      选择该批全部数据
      例如：select 2 all

  select <批次> id <整数ID>
      选择指定 ID
      例如：select 2 id 11320178070873077

  select <批次> range <起始ID> <结束ID>
      按整数 ID 范围选择
      例如：select 2 range 10000000000000000 50000000000000000

  exclude <批次> all
      排除该批全部数据

  exclude <批次> id <整数ID>
      排除指定 ID

  exclude <批次> range <起始ID> <结束ID>
      按整数 ID 范围排除

  plan
      生成本地删除计划

  help
      显示帮助

  quit
      退出

注意：
  第三批永远受保护，不允许进入删除计划。
  每次选择或排除都会自动保存审核进度。
"""


def main():
    reviewer = Reviewer()

    print("\nQdrant Batch Reviewer")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Scan ID: {SCAN_ID}")

    reviewer.status()
    print(HELP)

    while True:
        try:
            raw = input("\nreview> ").strip()

            if not raw:
                continue

            parts = raw.split()
            command = parts[0].lower()

            if command == "quit":
                reviewer.save_review()
                print("审核进度已保存，退出。")
                break

            elif command == "help":
                print(HELP)

            elif command == "status":
                reviewer.status()

            elif command == "list":
                if len(parts) < 2:
                    print("用法：list <批次> [offset] [limit]")
                    continue

                batch_no = int(parts[1])
                offset = int(parts[2]) if len(parts) >= 3 else 0
                limit = int(parts[3]) if len(parts) >= 4 else 20

                reviewer.list_records(batch_no, offset, limit)

            elif command in ("select", "exclude"):
                if len(parts) < 3:
                    print("参数不足，请使用 help 查看帮助")
                    continue

                batch_no = int(parts[1])
                mode = parts[2].lower()

                if mode == "all":
                    reviewer.change_selection(
                        command,
                        batch_no,
                        "all"
                    )

                elif mode == "id" and len(parts) == 4:
                    reviewer.change_selection(
                        command,
                        batch_no,
                        "id",
                        parts[3]
                    )

                elif mode == "range" and len(parts) == 5:
                    reviewer.change_selection(
                        command,
                        batch_no,
                        "range",
                        parts[3],
                        parts[4]
                    )

                else:
                    print("命令格式不正确，请使用 help 查看帮助")

            elif command == "plan":
                reviewer.save_review()
                reviewer.generate_plan()

            else:
                print("未知命令，请输入 help")

        except (ValueError, TypeError) as exc:
            print(f"[ERROR] 参数错误：{exc}")

        except KeyboardInterrupt:
            print("\n审核中断，正在保存...")
            reviewer.save_review()
            print("审核进度已保存。")
            break


if __name__ == "__main__":
    main()
# uv run python -m app.qdrant-cleaner.review_batches