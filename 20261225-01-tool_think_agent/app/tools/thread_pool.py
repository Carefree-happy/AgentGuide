import threading
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError


class ThreadPoolBusyError(RuntimeError):
    """线程池资源不足，拒绝新任务。"""

class BoundedThreadPoolExecutor:

    def __init__(self, max_workers: int, max_queue: int):
        if max_workers <= 0 or max_queue < 0:
            raise ValueError("线程数必须大于 0，队列容量不能小于 0")

        self._executor = ThreadPoolExecutor(
            max_workers=max_workers
        )

        # 同时限制执行中和排队中的任务总数
        self._semaphore = threading.BoundedSemaphore(
            max_workers + max_queue
        )

    def submit(self, fn, *args, **kwargs):
        # 不等待资源，资源不足直接拒绝
        if not self._semaphore.acquire(blocking=False):
            raise ThreadPoolBusyError(
                "线程池繁忙，任务队列已满"
            )

        try:
            future = self._executor.submit(
                fn, *args, **kwargs
            )
        except Exception:
            self._semaphore.release()
            raise

        # 任务完成或被取消后释放名额
        future.add_done_callback(
            lambda _: self._semaphore.release()
        )

        return future

    def shutdown(self, wait=True):
        self._executor.shutdown(wait=wait)

# ============================================================
# 线程池隔离：Bulkhead
# ============================================================

_EXECUTORS = {
    "memory": BoundedThreadPoolExecutor(
        max_workers=5,
        max_queue=10,
    ),
    "http": BoundedThreadPoolExecutor(
        max_workers=5,
        max_queue=10,
    ),
    "database": BoundedThreadPoolExecutor(
        max_workers=5,
        max_queue=10,
    ),
}

# 工具名称 -> 线程池分组
TOOL_EXECUTOR_GROUPS = {
    "search_personal_memory": "memory",
    "get_weather": "http",
    "get_post": "http",
    "recommend_activity": "http",
    "query_database": "database",
}

def get_tool_executor(tool):
    """根据工具名称获取对应的隔离线程池。"""

    tool_name = getattr(tool, "name", None)

    if not tool_name:
        raise ValueError("工具缺少 name 属性，无法分配线程池")

    group = TOOL_EXECUTOR_GROUPS.get(tool_name)

    if group is None:
        raise ValueError(
            f"工具 {tool_name!r} 未配置线程池分组，"
            "请在 TOOL_EXECUTOR_GROUPS 中显式配置"
        )

    executor = _EXECUTORS.get(group)

    if executor is None:
        raise ValueError(
            f"工具 {tool_name!r} 配置了不存在的线程池分组：{group!r}"
        )

    return executor

def validate_executor_config(tools):
    """检查工具注册表与线程池分组配置是否一致。"""

    tool_names = {
        tool.name for tool in tools
    }

    configured_names = set(TOOL_EXECUTOR_GROUPS)

    # 已注册但没有线程池配置的工具
    missing = tool_names - configured_names

    # 配置了但没有注册的工具
    unused = configured_names - tool_names

    # 配置了不存在的线程池
    invalid_groups = {
        name: group
        for name, group in TOOL_EXECUTOR_GROUPS.items()
        if group not in _EXECUTORS
    }

    errors = []

    if missing:
        errors.append(f"以下工具未配置线程池：{sorted(missing)}")

    if unused:
        errors.append(f"以下配置没有对应工具：{sorted(unused)}")

    if invalid_groups:
        errors.append(f"以下工具配置了不存在的线程池：{invalid_groups}")

    if errors:
        raise ValueError(
            "线程池配置校验失败：\n" + "\n".join(errors)
        )