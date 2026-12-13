
from dataclasses import dataclass
from time import perf_counter


@dataclass
class Timer:
    """高精度计时器，记录程序执行耗时。"""

    start_time: float = 0.0
    end_time: float = 0.0

    def start(self) -> None:
        """开始计时。"""
        self.start_time = perf_counter()
        self.end_time = 0.0

    def stop(self) -> float:
        """
        结束计时。

        Returns:
            执行耗时，单位毫秒。
        """
        if self.start_time == 0.0:
            raise RuntimeError("计时器尚未启动")

        if self.end_time == 0.0:
            self.end_time = perf_counter()

        return self.elapsed_ms

    @property
    def elapsed_ms(self) -> float:
        """获取当前已消耗时间，单位毫秒。"""
        if self.start_time == 0.0:
            raise RuntimeError("计时器尚未启动")

        end_time = self.end_time or perf_counter()

        return (end_time - self.start_time) * 1000
