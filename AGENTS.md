# trie-encoder

A standalone Git-installable Python package (`trie-encoder`, import name `trie_encoder`) for loading word dictionaries, managing UTF-8 alphabets, constructing in-memory tries, and serializing/deserializing tries to and from a depth-first encoded text format.

## Package Structure

```text
trie-encoder/
├── AGENTS.md                  # Package specification and agent guidelines (this file)
├── README.md                  # Installation, usage, and test instructions
├── pyproject.toml             # PEP 621 package metadata (setuptools src layout, pytest config)
├── .gitignore                 # Standard Python/macOS ignore rules
├── src/
│   └── trie_encoder/
│       ├── __init__.py        # Public package exports (__all__)
│       ├── main.py            # High-level orchestration (encapsulate)
│       ├── loader.py          # Dictionary source validation and streaming line reader
│       ├── alphabet.py        # Alphabet construction, normalization, and validation
│       └── trie.py            # Trie data structure, DFS encoding, and decoding
├── data/                      # Static test input datasets (see data/AGENTS.md)
│   ├── AGENTS.md
│   ├── basic_english/
│   └── spanish_utf8/
└── test/                      # Unit tests (see test/AGENTS.md)
    ├── AGENTS.md
    ├── test_loader.py
    ├── test_alphabet.py
    └── test_trie.py
```

## Public API Surface (`src/trie_encoder/__init__.py`)

Exports:
- `Trie`, `TrieEncoding`, `TrieNode`
- `TrieAlphabet`
- `load_dictionary`
- `encapsulate`

## Module Specifications

### `main.py` — High-Level Orchestration
- **`encapsulate(file_dictionary: Path | str, file_encapsulate: Path | str, alphabet: TrieAlphabet | Path | str | None = None) -> None`**
  - Builds or reuses a `TrieAlphabet` (derived from `file_dictionary` when `alphabet` is `None`, or loaded via `create_alphabet_from_file` when a path is passed).
  - Streams words via `load_dictionary(file_dictionary)` into a `Trie` and writes the encoded output to `file_encapsulate` via `encode_trie`.

### `loader.py` — Dictionary Loading & Validation
- **`load_dictionary(file_source: Path | str) -> Iterator[str]`**
  - Public interface for loading a `.txt` dictionary file (one word per line).
  - Supported sources:
    1. **Local file**: converts to `Path`, validates eagerly with `_check_file_correctness`, and streams via `_load_dictionary_from_local`.
    2. **HTTP/HTTPS remote `.txt` file**: validates `.txt` suffix, downloads into a `tempfile.TemporaryDirectory()` via `urllib.request.urlopen`, validates with `_check_file_correctness`, and streams via `_load_dictionary_from_local`.
    3. **GitHub repository `blob` URL (TBD)**: raises `NotImplementedError`.
  - Raises `ValueError` for unrecognized schemes, non-`.txt` files, or invalid word lines.
- **`_load_dictionary_from_local(local_file: Path) -> Iterator[str]`**
  - Streams words line-by-line (`utf-8`), stripping `\r\n`, and validates that each line is non-empty and passes `word.isalpha()` (supports UTF-8 letters such as `ñ`, `ú`; rejects spaces, digits, and punctuation).
- **`_check_file_correctness(local_file: Path) -> None`**
  - Verifies `local_file` exists, is a regular file, is readable (`os.access(..., os.R_OK)`), and has a `.txt` extension.

### `alphabet.py` — Alphabet Management
- **`TrieAlphabet`**
  - Attributes:
    - `empty: bool` — initialized to `True`; prevents re-initialization once populated (raises `RuntimeError`).
    - `alphabet: set[str]` — initialized to `set()`; stores uppercase UTF-8 characters.
  - Methods:
    - `create_alphabet_from_dictionary(self, file: Path | str) -> None`: Reads words via `load_dictionary`, extracts and uppercases all characters into `self.alphabet`, and sets `self.empty = False`.
    - `create_alphabet_from_file(self, file: Path | str) -> None`: Reads one UTF-8 letter per line via `load_dictionary` (raises `ValueError` on multi-character entries), uppercases each, and sets `self.empty = False`.
    - `create_alphabet_from_string(self, letters: str) -> None`: Validates alphabetic characters from a string, uppercases them, and sets `self.empty = False`.
    - `is_in_alphabet(self, letter: str) -> bool`: Raises `RuntimeError` if `self.empty` is `True`; otherwise returns whether `len(letter) == 1` and `letter.upper() in self.alphabet`.
    - `get_alphabet(self) -> str`: Returns `""` if empty, otherwise `"".join(sorted(self.alphabet))` for deterministic output.

### `trie.py` — Trie Data Structure & Codec
- **`TrieNode`**
  - Attributes: `value: str`, `children: dict[str, TrieNode]` (initialized to `{}`), `parent: TrieNode | None`, `is_word: bool`.
- **`TrieEncoding`** (`@dataclass`)
  - Default markers and version: `GO_DOWN = 0`, `GO_UP = 1`, `IS_WORD = 2`, `EOT = 99`, `VERSION = 261129`.
  - `change_version(self, code: dict[str, Any]) -> None`: Updates markers and `VERSION` from `code`.
- **`Trie`**
  - Attributes: `_alphabet: TrieAlphabet | None`, `_trie_root: TrieNode`, `_encoding: TrieEncoding`.
  - Methods:
    - `__init__(self, alphabet: TrieAlphabet | str | None = None, encoding: TrieEncoding | None = None) -> None`
    - `add_alphabet(self, alphabet: TrieAlphabet | str) -> None`
    - `add_word(self, new_word: str) -> bool`: Requires initialized alphabet; returns `False` for empty or duplicate words; raises `ValueError` if any character is outside the alphabet; normalizes to uppercase and inserts/marks nodes; returns `True` when newly added.
    - `search(self, word: str) -> bool`: Requires initialized alphabet; normalizes to uppercase and returns `True` only if `word` exists as a complete word in the trie.
    - `encode_trie(self, file_output: Path | str) -> bool`: Validates that single-character markers (`GO_DOWN`, `GO_UP`, `IS_WORD`) are distinct and do not collide with `self._alphabet`, performs iterative deterministic DFS (sorted child keys), wraps output at 80 chars, and writes to `file_output`.
    - `decode_trie(self, file: Path | str) -> None`: Validates file, version line, alphabet lines, DFS token stream, and `EOT` terminator, reconstructing `_alphabet` and `_trie_root`.
    - `from_encoded_file(cls, file: Path | str, encoding: TrieEncoding | None = None) -> Trie`: Classmethod returning a decoded `Trie`.

## Encoded Trie File Format (`encode_trie` / `decode_trie`)

1. **Line 1**: Encoding version (`TrieEncoding.VERSION`, default `261129`).
2. **Following line(s)**: Sorted alphabet string wrapped at 80 characters per line (terminated when a line equals `EOT` or begins with `GO_DOWN`).
3. **Body**: Iterative DFS token stream wrapped at 80 characters per line:
   - Enter child: `GO_DOWN` followed by node character.
   - Word terminal: `IS_WORD` immediately after node character when `node.is_word` is `True`.
   - Exit child: `GO_UP` after visiting all sorted children.
4. **Final line**: `EOT` marker alone (`99`).

## What Changed From Initial Draft

- Migrated flat module files into `src/trie_encoder/` with relative imports, `pyproject.toml`, `README.md`, and `.gitignore` for Git package distribution (`trie-encoder` / `trie_encoder`).
- Populated `__init__.py` public exports (`__all__`).
- Fixed missing `self` parameters across `TrieAlphabet` and `Trie`, initialized `TrieAlphabet.alphabet` and `TrieNode.children`, sorted `TrieAlphabet.get_alphabet()`, and replaced `TrieEncoding(enumerate)` with a `@dataclass`.
- Fixed `Trie.add_word` infinite-loop/off-by-one indexing bugs, case normalization, and `bool` return behavior, and updated `Trie.__init__`/`add_alphabet` to handle `TrieAlphabet | str`.
- Implemented `load_dictionary` local validation (Unicode `word.isalpha()` supporting UTF-8 letters), WIP HTTP `.txt` download via `tempfile`, `encapsulate`, and iterative `encode_trie` / `decode_trie` (`from_encoded_file`).
- Added `data/basic_english/` and `data/spanish_utf8/` sample datasets and 19 `unittest` cases across `test/test_loader.py`, `test/test_alphabet.py`, and `test/test_trie.py`.
