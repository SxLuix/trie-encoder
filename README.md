# trie-encoder

A Python package for loading word dictionaries, managing UTF-8 alphabets, building in-memory tries, and encoding/decoding them into compact depth-first text files.

## Installation

Install directly from Git or locally in editable mode:

```bash
pip install git+https://github.com/<owner>/trie-encoder.git
# or locally:
pip install -e .
```

## Usage

```python
from pathlib import Path
from trie_encoder import Trie, TrieAlphabet, encapsulate, load_dictionary

encapsulate(Path("words.txt"), Path("words.trie"))

decoded = Trie.from_encoded_file(Path("words.trie"))
assert decoded.search("word")
```

## Running Tests

```bash
PYTHONPATH=src python -m unittest discover -s test -v
```
