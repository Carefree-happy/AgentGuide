
#include "semaphore.h"

#include <mutex>
#include <condition_variable>
#include <chrono>
#include <stdexcept>

class Semaphore {
private:
    int permits;
    const int maximum;

    std::mutex mutex;
    std::condition_variable condition;

public:
    Semaphore(int initial, int max)
        : permits(initial), maximum(max) {

        if (max <= 0 || initial < 0 || initial > max) {
            throw std::invalid_argument("Invalid semaphore capacity");
        }
    }

    // 阻塞获取
    void acquire() {
        std::unique_lock<std::mutex> lock(mutex);

        // 没有许可就进入等待
        condition.wait(lock, [this] {
            return permits > 0;
        });

        // 获得许可
        --permits;
    }

    // 非阻塞获取
    bool try_acquire() {
        std::lock_guard<std::mutex> lock(mutex);

        if (permits == 0) {
            return false;
        }

        --permits;
        return true;
    }

    // 超时获取
    bool acquire_for(int timeout_ms) {
        std::unique_lock<std::mutex> lock(mutex);

        bool available = condition.wait_for(
            lock,
            std::chrono::milliseconds(timeout_ms),
            [this] {
                return permits > 0;
            }
        );

        if (!available) {
            return false;
        }

        --permits;
        return true;
    }

    // 释放许可
    bool release() {
        {
            std::lock_guard<std::mutex> lock(mutex);

            // 防止许可数量超过最大容量
            if (permits >= maximum) {
                return false;
            }

            ++permits;
        }

        // 唤醒一个等待线程
        condition.notify_one();

        return true;
    }

    int available() {
        std::lock_guard<std::mutex> lock(mutex);
        return permits;
    }
};


// ================= C ABI =================

extern "C" {

SemaphoreHandle semaphore_create(int initial, int maximum) {
    try {
        return new Semaphore(initial, maximum);
    } catch (...) {
        return nullptr;
    }
}

int semaphore_acquire(SemaphoreHandle handle) {
    if (!handle) return -1;

    try {
        static_cast<Semaphore*>(handle)->acquire();
        return 1;
    } catch (...) {
        return -1;
    }
}

int semaphore_try_acquire(SemaphoreHandle handle) {
    if (!handle) return -1;

    try {
        return static_cast<Semaphore*>(handle)->try_acquire() ? 1 : 0;
    } catch (...) {
        return -1;
    }
}

int semaphore_acquire_for(
    SemaphoreHandle handle,
    int timeout_ms
) {
    if (!handle || timeout_ms < 0) return -1;

    try {
        return static_cast<Semaphore*>(handle)
            ->acquire_for(timeout_ms) ? 1 : 0;
    } catch (...) {
        return -1;
    }
}

int semaphore_release(SemaphoreHandle handle) {
    if (!handle) return -1;

    try {
        return static_cast<Semaphore*>(handle)->release() ? 1 : 0;
    } catch (...) {
        return -1;
    }
}

int semaphore_available(SemaphoreHandle handle) {
    if (!handle) return -1;

    try {
        return static_cast<Semaphore*>(handle)->available();
    } catch (...) {
        return -1;
    }
}

void semaphore_destroy(SemaphoreHandle handle) {
    delete static_cast<Semaphore*>(handle);
}

}
