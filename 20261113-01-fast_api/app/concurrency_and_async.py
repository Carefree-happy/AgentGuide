import time
import threading
import asyncio

# ---------------------- 1. 同步阻塞版本（Sequential） ----------------------
def sync_task(name: str, delay: float):
    print(f"sync start {name}")
    time.sleep(delay)  # 阻塞等待，卡住整个线程
    print(f"sync done {name}")
    return name

def run_sync():
    start = time.time()
    sync_task("A", 1)
    sync_task("B", 1)
    sync_task("C", 1)
    print(f"sync total time: {time.time() - start:.2f}s\n")

# ---------------------- 2. 并发：多线程 Threading ----------------------
def thread_task(name: str, delay: float):
    print(f"thread start {name}")
    time.sleep(delay)  # sleep 时释放 GIL，其他线程可以跑
    print(f"thread done {name}")

def run_thread():
    start = time.time()
    t1 = threading.Thread(target=thread_task, args=("A", 1))
    t2 = threading.Thread(target=thread_task, args=("B", 1))
    t3 = threading.Thread(target=thread_task, args=("C", 1))
    t1.start()
    t2.start()
    t3.start()
    t1.join()
    t2.join()
    t3.join()
    print(f"thread total time: {time.time() - start:.2f}s\n")

# ---------------------- 3. 异步 asyncio（协程） ----------------------
async def async_task(name: str, delay: float):
    print(f"async start {name}")
    await asyncio.sleep(delay)  # 主动让出事件循环，不阻塞
    print(f"async done {name}")

async def run_async():
    start = time.time()
    tasks = [
        async_task("A", 1),
        async_task("B", 1),
        async_task("C", 1),
    ]
    await asyncio.gather(*tasks)
    print(f"async total time: {time.time() - start:.2f}s\n")


def Concurrency_and_Async_test():
    run_sync()
    run_thread()
    asyncio.run(run_async())

# example two
# 阻塞同步函数，不支持 await
def blocking_work():
    print("开始阻塞任务，会卡住事件循环")
    time.sleep(2)   # 普通 sleep，不会让出
    print("阻塞任务结束")

async def good_task(name: str):
    print(f"正常协程 {name} 开始")
    await asyncio.sleep(2)
    print(f"正常协程 {name} 结束")

async def bad_demo():
    start = time.time()

    # 两个正常协程 + 一个阻塞函数一起跑
    t1 = asyncio.create_task(good_task("A"))
    t2 = asyncio.create_task(good_task("B"))

    # ❌ 错误：直接在协程里调用阻塞同步代码
    blocking_work()

    await t1
    await t2
    print(f"总耗时：{time.time() - start:.2f}s")

async def fix_demo():
    start = time.time()
    t1 = asyncio.create_task(good_task("A"))
    t2 = asyncio.create_task(good_task("B"))

    # ✅ 正确：把阻塞函数丢到线程池跑，不卡事件循环
    await asyncio.to_thread(blocking_work)

    await t1
    await t2
    print(f"【修复版】总耗时：{time.time() - start:.2f}s")

def bed_fix_demo():
    print("===== 错误版本 =====")
    asyncio.run(bad_demo())

    print("\n===== 修复版本 =====")
    asyncio.run(fix_demo())
