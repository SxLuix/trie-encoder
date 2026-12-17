# Test Suite (`test/`)

Unit tests use Python's standard library `unittest` (with `pytest` also configured in `pyproject.toml`) to verify every module under `src/trie_encoder/`.

## Running Tests

```bash
PYTHONPATH=src python -m unittest discover -s test -v
```

## Coverage Conventions

- Every module in `src/trie_encoder/` (`loader.py`, `alphabet.py`, `trie.py`, `main.py`) must have corresponding unit test coverage in `test/`.
- Static input datasets live under `data/<scenario_name>/` (e.g., `data/basic_english/`, `data/spanish_utf8/`).
- Remote HTTP behavior in `test_loader.py` must be mocked rather than making live network requests.
