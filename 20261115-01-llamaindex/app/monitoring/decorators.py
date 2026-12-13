
import logging
from functools import wraps
from typing import Any, Callable, TypeVar

from app.monitoring.context import get_metrics
from app.monitoring.timer import Timer


logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def _get_metric_parent(metrics: Any, metric_path: str) -> tuple[Any, str]:
    """根据点分隔路径，找到指标所属对象和属性名。"""
    parts = metric_path.split(".")

    if not all(parts):
        raise ValueError(f"无效的指标路径：{metric_path}")

    parent = metrics

    for part in parts[:-1]:
        if not hasattr(parent, part):
            raise AttributeError(f"指标路径不存在：{metric_path}")

        parent = getattr(parent, part)

    attribute = parts[-1]

    if not hasattr(parent, attribute):
        raise AttributeError(f"指标路径不存在：{metric_path}")

    return parent, attribute


def _add_metric(metrics: Any, metric_path: str, value: float) -> None:
    """将耗时累加到指定指标。"""
    parent, attribute = _get_metric_parent(metrics, metric_path)
    current_value = getattr(parent, attribute)

    if not isinstance(current_value, (int, float)):
        raise TypeError(f"指标必须是数值类型：{metric_path}")

    setattr(parent, attribute, current_value + value)


def monitor_time(
    metric_path: str,
    count_path: str | None = None,
) -> Callable[[F], F]:
    """
    监控同步函数的执行耗时。

    Args:
        metric_path: 耗时指标路径，例如 retrieval.dense_search_ms。
        count_path: 调用次数指标路径，例如 retrieval.dense_call_count。
    """

    def decorator(func: F) -> F:

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            metrics = get_metrics()

            # 没有请求监控上下文时，不影响原业务函数执行
            if metrics is None:
                return func(*args, **kwargs)

            timer = Timer()
            timer.start()

            try:
                return func(*args, **kwargs)

            except Exception:
                logger.exception(
                    "监控函数执行异常：%s",
                    func.__qualname__,
                )
                raise

            finally:
                # 无论函数正常返回还是异常退出，都记录耗时
                elapsed_ms = timer.stop()

                _add_metric(
                    metrics=metrics,
                    metric_path=metric_path,
                    value=elapsed_ms,
                )

                if count_path is not None:
                    _add_metric(
                        metrics=metrics,
                        metric_path=count_path,
                        value=1,
                    )

        return wrapper  # type: ignore[return-value]

    return decorator
