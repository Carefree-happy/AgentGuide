
#ifndef SEMAPHORE_H
#define SEMAPHORE_H

#ifdef __cplusplus
extern "C" {
#endif

typedef void* SemaphoreHandle;

// 创建 Semaphore
SemaphoreHandle semaphore_create(int initial, int maximum);

// 阻塞获取许可
int semaphore_acquire(SemaphoreHandle handle);

// 非阻塞获取许可
int semaphore_try_acquire(SemaphoreHandle handle);

// 超时获取许可，timeout_ms 为毫秒
int semaphore_acquire_for(
    SemaphoreHandle handle,
    int timeout_ms
);

// 释放许可
int semaphore_release(SemaphoreHandle handle);

// 查询当前可用许可数量
int semaphore_available(SemaphoreHandle handle);

// 销毁 Semaphore
void semaphore_destroy(SemaphoreHandle handle);

#ifdef __cplusplus
}
#endif

#endif
