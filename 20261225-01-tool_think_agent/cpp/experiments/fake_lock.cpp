#include <iostream>
#include <thread>

volatile bool locked = false;
volatile int counter = 0;

void worker() {
    for (int i = 0; i < 100000; i++) {
        while (locked) {
        }

        locked = true;

        counter++;

        locked = false;
    }
}

int main() {
    std::thread t1(worker);
    std::thread t2(worker);

    t1.join();
    t2.join();

    std::cout << "实际结果: " << counter << std::endl;
    std::cout << "预期结果: 200000" << std::endl;
}