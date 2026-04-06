## Coding style (Python)
- **KISS:** Simplest code that works. Functional over OOP. Classes only when state is essential.
- **Vectorization:** vectorized operations over loops.
- **Readability:** Descriptive names (`image_height` not `h`).
- **Type hints:** All function signatures, docstrings with specs.
- **Error handling:** Never bare `except:`. Handle specific exceptions. Fail fast.
- **Paths:** Use `os.path` by default. Only `pathlib.Path` when explicitly needed.
- **Reproducibility:** Set seeds when requested.