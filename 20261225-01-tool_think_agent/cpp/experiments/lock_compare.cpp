
#include <iostream>
#include <thread>
#include <atomic>
#include <vector>
#include <chrono>
#include <algorithm>

// ==================================================
// 实验一：普通 bool 实现的假锁
// ==================================================

bool fake_locked = false;

int fake_counter = 0;

// 仅用于观察，不作为同步保障
std::atomic<int> fake_inside{0};
std::atomic<int> fake_max_inside{0};

void fake_lock_worker(int iterations) {

    for (int i = 0; i < iterations; i++) {

        // 错误的锁实现
        while (true) {
            if (!fake_locked) {

                // 故意扩大竞争窗口
                std::this_thread::yield();

                fake_locked = true;
                break;
            }

            std::this_thread::yield();
        }

        // 进入临界区
        int current = ++fake_inside;

        int old_max = fake_max_inside.load();

        while (current > old_max &&
               !fake_max_inside.compare_exchange_weak(
                   old_max, current)) {
        }

        // 模拟实际业务操作
        fake_counter++;

        std::this_thread::sleep_for(
            std::chrono::microseconds(1)
        );

        // 离开临界区
        --fake_inside;

        fake_locked = false;
    }
}


// ==================================================
// 实验二：atomic<bool> + CAS 实现正确的锁
// ==================================================

std::atomic<bool> real_locked{false};

int real_counter = 0;

std::atomic<int> real_inside{0};
std::atomic<int> real_max_inside{0};

void real_lock_acquire() {

    bool expected = false;

    while (!real_locked.compare_exchange_weak(
        expected,
        true,
        std::memory_order_acquire
    )) {

        // CAS 失败后重置期望值
        expected = false;

        std::this_thread::yield();
    }
}

void real_lock_release() {

    real_locked.store(
        false,
        std::memory_order_release
    );
}

void real_lock_worker(int iterations) {

    for (int i = 0; i < iterations; i++) {

        real_lock_acquire();

        // 进入临界区
        int current = ++real_inside;

        int old_max = real_max_inside.load();

        while (current > old_max &&
               !real_max_inside.compare_exchange_weak(
                   old_max, current)) {
        }

        // 模拟实际业务操作
        real_counter++;

        std::this_thread::sleep_for(
            std::chrono::microseconds(1)
        );

        // 离开临界区
        --real_inside;

        real_lock_release();
    }
}


// ==================================================
// 主程序
// ==================================================

int main() {

    const int thread_count = 10;
    const int iterations = 10000;

    std::cout << "========== 实验一：普通 bool 假锁 =========="
              << std::endl;

    {
        std::vector<std::thread> threads;

        for (int i = 0; i < thread_count; i++) {
            threads.emplace_back(
                fake_lock_worker,
                iterations
            );
        }

        for (auto& t : threads) {
            t.join();
        }

        std::cout << "预期计数: "
                  << thread_count * iterations
                  << std::endl;

        std::cout << "实际计数: "
                  << fake_counter
                  << std::endl;

        std::cout << "最大同时进入临界区线程数: "
                  << fake_max_inside.load()
                  << std::endl;
    }

    std::cout << "\n========== 实验二：CAS 原子锁 =========="
              << std::endl;

    {
        std::vector<std::thread> threads;

        for (int i = 0; i < thread_count; i++) {
            threads.emplace_back(
                real_lock_worker,
                iterations
            );
        }

        for (auto& t : threads) {
            t.join();
        }

        std::cout << "预期计数: "
                  << thread_count * iterations
                  << std::endl;

        std::cout << "实际计数: "
                  << real_counter
                  << std::endl;

        std::cout << "最大同时进入临界区线程数: "
                  << real_max_inside.load()
                  << std::endl;
    }

    return 0;
}
