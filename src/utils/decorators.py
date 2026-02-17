import time
import functools
import logging

logger = logging.getLogger(__name__)

def time_execution(func):
    """
    Decorator to measure the execution time of a function.
    
    Args:
        func (callable): The function to measure.
        
    Returns:
        callable: The wrapped function.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            end_time = time.perf_counter()
            execution_time = end_time - start_time
            logger.info(f"Function '{func.__name__}' executed in {execution_time:.4f} seconds")
    return wrapper
