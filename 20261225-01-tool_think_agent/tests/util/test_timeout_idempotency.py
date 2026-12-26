import time
import threading
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

_executor = ThreadPoolExecutor(max_workers=10)

# 保存每个幂等键对应的执行任务
_idempotency_records = {}
_lock = threading.Lock()


def execute_idempotent(tool, args: dict, idempotency_key: str, timeout: float = 2):
    """
    使用幂等键执行任务。
    相同幂等键始终复用第一次提交的 Future。
    """
    with _lock:
        future = _idempotency_records.get(idempotency_key)

        if future is None:
            print("首次请求，提交支付任务")

            if hasattr(tool, "invoke"):
                future = _executor.submit(tool.invoke, args)
            else:
                future = _executor.submit(tool, **args)

            _idempotency_records[idempotency_key] = future
        else:
            print("检测到重复请求，复用之前的支付任务")

    try:
        return future.result(timeout=timeout)
    except FutureTimeoutError:
        raise TimeoutError(f"请求超过 {timeout} 秒，客户端等待超时")


def slow_payment(order_id: str, amount: float):
    """模拟耗时 4 秒的支付操作。"""
    print(f"开始处理支付：{order_id}")

    time.sleep(4)

    result = {
        "order_id": order_id,
        "amount": amount,
        "status": "success",
    }

    print(f"支付完成：{order_id}")
    return result


def order_payment():
    order_id = "order_001"
    amount = 100

    # 同一笔业务的重试必须使用同一个幂等键
    idempotency_key = "payment_order_001"

    print("\n========== 第一次请求 ==========")

    try:
        result = execute_idempotent(
            slow_payment,
            {"order_id": order_id, "amount": amount},
            idempotency_key,
            timeout=2,
        )
        print("支付结果：", result)

    except TimeoutError as e:
        print("客户端收到：", e)

    print("\n========== 等待后台任务继续执行 ==========")
    time.sleep(2.5)

    print("\n========== 第二次请求（重试） ==========")

    try:
        result = execute_idempotent(
            slow_payment,
            {"order_id": order_id, "amount": amount},
            idempotency_key,
            timeout=2,
        )
        print("支付结果：", result)

    except TimeoutError as e:
        print("客户端收到：", e)


order_payment()

# PYTHONPATH=. uv run python tests/util/test_timeout_idempotency.py