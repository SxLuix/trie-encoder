"""Public interface for the trie_encoder package."""

from .alphabet import TrieAlphabet
from .loader import load_dictionary
from .main import encapsulate
from .trie import Trie, TrieEncoding, TrieNode

__all__ = [
    "Trie",
    "TrieAlphabet",
    "TrieEncoding",
    "TrieNode",
    "encapsulate",
    "load_dictionary",
]
