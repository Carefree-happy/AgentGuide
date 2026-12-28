
import ctypes
from pathlib import Path


LIBRARY_PATH = (
    Path(__file__).resolve().parents[2]
    / "build"
    / "libsemaphore.dylib"
)

_lib = ctypes.CDLL(str(LIBRARY_PATH))

# 声明 C++ 函数参数和返回值
_lib.semaphore_create.argtypes = [
    ctypes.c_int,
    ctypes.c_int,
]
_lib.semaphore_create.restype = ctypes.c_void_p

_lib.semaphore_acquire.argtypes = [ctypes.c_void_p]
_lib.semaphore_acquire.restype = ctypes.c_int

_lib.semaphore_try_acquire.argtypes = [ctypes.c_void_p]
_lib.semaphore_try_acquire.restype = ctypes.c_int

_lib.semaphore_acquire_for.argtypes = [
    ctypes.c_void_p,
    ctypes.c_int,
]
_lib.semaphore_acquire_for.restype = ctypes.c_int

_lib.semaphore_release.argtypes = [ctypes.c_void_p]
_lib.semaphore_release.restype = ctypes.c_int

_lib.semaphore_available.argtypes = [ctypes.c_void_p]
_lib.semaphore_available.restype = ctypes.c_int

_lib.semaphore_destroy.argtypes = [ctypes.c_void_p]
_lib.semaphore_destroy.restype = None


class Semaphore:
    def __init__(self, initial: int, maximum: int):
        self._handle = _lib.semaphore_create(initial, maximum)

        if not self._handle:
            raise ValueError("Semaphore 创建失败，请检查许可参数")

    def _check_open(self):
        if not self._handle:
            raise RuntimeError("Semaphore 已关闭")

    def acquire(self):
        self._check_open()

        result = _lib.semaphore_acquire(self._handle)

        if result != 1:
            raise RuntimeError("Semaphore acquire 失败")

    def try_acquire(self) -> bool:
        self._check_open()

        result = _lib.semaphore_try_acquire(self._handle)

        if result < 0:
            raise RuntimeError("Semaphore try_acquire 失败")

        return result == 1

    def acquire_for(self, timeout_ms: int) -> bool:
        self._check_open()

        if timeout_ms < 0:
            raise ValueError("timeout_ms 不能小于 0")

        result = _lib.semaphore_acquire_for(
            self._handle,
            timeout_ms,
        )

        if result < 0:
            raise RuntimeError("Semaphore acquire_for 失败")

        return result == 1

    def release(self):
        self._check_open()

        result = _lib.semaphore_release(self._handle)

        if result == 0:
            raise ValueError("许可数量已达到最大值")

        if result < 0:
            raise RuntimeError("Semaphore release 失败")

    @property
    def available(self) -> int:
        self._check_open()

        result = _lib.semaphore_available(self._handle)

        if result < 0:
            raise RuntimeError("获取许可数量失败")

        return result

    def close(self):
        if self._handle:
            _lib.semaphore_destroy(self._handle)
            self._handle = None
