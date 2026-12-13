import json
import logging
from dataclasses import asdict

from app.monitoring.metrics import RagMetrics


logger = logging.getLogger("rag.monitoring")


def log_metrics(
    metrics: RagMetrics,
    status: str = "success",
) -> None:
    """将一次 RAG 请求的监控指标输出为 JSON 日志。"""

    data = asdict(metrics)

    # 增加请求执行状态
    data["status"] = status

    logger.info(
        json.dumps(
            data,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )