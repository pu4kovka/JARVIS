from functools import wraps
import time
from typing import Callable


def timer(func: Callable):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        print(f"{func.__name__} отработала за {end - start:.4f} секунд")
        return result
    return wrapper


