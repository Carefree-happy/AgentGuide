
import logging
from functools import wraps
from typing import Any, Callable, TypeVar

from app.monitoring.context import get_metrics
from app.monitoring.timer import Timer
from time import perf_counter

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
    """将数值累加到指定指标。"""
    parent, attribute = _get_metric_parent(metrics, metric_path)
    current_value = getattr(parent, attribute)

    if not isinstance(current_value, (int, float)):
        raise TypeError(f"指标必须是数值类型：{metric_path}")

    setattr(parent, attribute, current_value + value)


def monitor_time(
    metric_path: str,
    count_path: str | None = None,
    result_count_path: str | None = None,
) -> Callable[[F], F]:
    """
    监控同步函数的执行耗时。

    Args:
        metric_path: 耗时指标路径。
        count_path: 函数调用次数指标路径。
        result_count_path: 根据返回值数量累加的指标路径。
                           返回值需要具有 queries 属性。
    """

    def decorator(func: F) -> F:

        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            metrics = get_metrics()

            # 没有监控上下文时，不影响原业务函数执行
            if metrics is None:
                return func(*args, **kwargs)

            timer = Timer()
            timer.start()

            result = None
            succeeded = False

            try:
                result = func(*args, **kwargs)
                succeeded = True
                return result

            except Exception:
                logger.exception(
                    "监控函数执行异常：%s",
                    func.__qualname__,
                )
                raise

            finally:
                # 正常返回或异常退出，都记录执行耗时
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

                # 仅在函数成功返回后统计实际结果数量
                if succeeded and result_count_path is not None:
                    queries = getattr(result, "queries", None)

                    if queries is None:
                        raise TypeError(
                            "result_count_path 要求函数返回值具有 queries 属性"
                        )

                    _add_metric(
                        metrics=metrics,
                        metric_path=result_count_path,
                        value=len(queries),
                    )

        return wrapper  # type: ignore[return-value]

    return decorator

def monitor_retry_count(
    metric_path: str = "llm.retry_count",
) -> Callable[[F], F]:
    """监控每次 call_with_retry 调用的实际重试次数。"""

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            metrics = get_metrics()

            if metrics is None:
                return func(*args, **kwargs)

            metrics.llm.call_count += 1

            # 保存当前调用的独立索引
            call_index = len(metrics.llm.retry_counts)
            metrics.llm.retry_counts.append(0)

            def record_retry() -> None:
                _add_metric(metrics, metric_path, 1)
                metrics.llm.retry_counts[call_index] += 1

            original_callback = kwargs.get("on_retry")

            def combined_callback() -> None:
                record_retry()

                if original_callback is not None:
                    original_callback()

            kwargs["on_retry"] = combined_callback

            return func(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator

def monitor_counts(
    input_count_path: str,
    result_count_path: str,
    input_arg: str = "context_items",
) -> Callable[[F], F]:
    """统计函数输入和输出列表的数量。"""

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            metrics = get_metrics()

            if metrics is None:
                return func(*args, **kwargs)

            # 获取输入参数
            input_items = kwargs.get(input_arg)

            if input_items is None:
                # 支持通过位置参数传入
                import inspect

                bound = inspect.signature(func).bind(*args, **kwargs)
                input_items = bound.arguments.get(input_arg)

            try:
                result = func(*args, **kwargs)
            except Exception:
                raise

            # 统计输入、输出数量
            _add_metric(
                metrics,
                input_count_path,
                len(input_items),
            )

            _add_metric(
                metrics,
                result_count_path,
                len(result),
            )

            return result

        return wrapper  # type: ignore[return-value]

    return decorator

def monitor_elapsed(
    metric_path: str,
) -> Callable[[F], F]:
    """监控函数完整墙钟耗时，支持同步函数。"""

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            metrics = get_metrics()

            if metrics is None:
                return func(*args, **kwargs)

            start_time = perf_counter()

            try:
                return func(*args, **kwargs)
            finally:
                elapsed_ms = (perf_counter() - start_time) * 1000

                try:
                    _add_metric(metrics, metric_path, elapsed_ms)
                except Exception:
                    logger.exception(
                        "记录耗时指标失败：%s",
                        metric_path,
                    )

        return wrapper  # type: ignore[return-value]

    return decorator

def monitor_result_count(
    metric_path: str,
) -> Callable[[F], F]:
    """统计函数返回列表的数量。"""

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            metrics = get_metrics()

            result = func(*args, **kwargs)

            if metrics is None:
                return result

            try:
                _add_metric(
                    metrics,
                    metric_path,
                    len(result),
                )
            except Exception:
                logger.exception(
                    "记录结果数量失败：%s",
                    metric_path,
                )

            return result

        return wrapper  # type: ignore[return-value]

    return decorator