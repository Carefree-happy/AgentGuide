import threading
import time
import uuid

payment_records = {}
payment_lock = threading.Lock()


def create_payment(order_id: str, amount: float, idempotency_key: str):
    # 锁住检查和创建过程
    with payment_lock:
        if idempotency_key in payment_records:
            print(f"{threading.current_thread().name}：检测到重复请求")
            return payment_records[idempotency_key]

        print(f"{threading.current_thread().name}：首次请求，创建支付任务")

        # 先登记任务，避免其他线程重复创建
        payment_records[idempotency_key] = {
            "order_id": order_id,
            "amount": amount,
            "status": "processing",
        }

    # 真正的支付操作不必一直占用锁
    time.sleep(2)

    result = {
        "order_id": order_id,
        "amount": amount,
        "status": "success",
    }

    with payment_lock:
        payment_records[idempotency_key] = result

    print(f"{threading.current_thread().name}：支付完成")
    return result


def order_payment():
    idempotency_key = str(uuid.uuid4())

    def request():
        result = create_payment(
            order_id="order_001",
            amount=100,
            idempotency_key=idempotency_key,
        )
        print(threading.current_thread().name, result)

    threads = [
        threading.Thread(target=request, name="请求A"),
        threading.Thread(target=request, name="请求B"),
    ]

    for thread in threads:
        thread.start()

    for thread in threads:
        thread.join()


order_payment()

# PYTHONPATH=. uv run python tests/util/test_timeout_idempotency_safe.py