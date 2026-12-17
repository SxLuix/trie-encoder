"""High-level orchestration entrypoints for trie_encoder."""

from pathlib import Path

from .alphabet import TrieAlphabet
from .loader import load_dictionary
from .trie import Trie


def encapsulate(
    file_dictionary: Path | str,
    file_encapsulate: Path | str,
    alphabet: TrieAlphabet | Path | str | None = None,
) -> None:
    """Load a dictionary file, build a trie, and save its encoded representation.

    Args:
        file_dictionary: Path or source of a ``.txt`` file containing one word per line.
        file_encapsulate: Destination file path for the encoded trie.
        alphabet: Optional pre-built :class:`TrieAlphabet` or path to a one-letter-per-line
            alphabet file. When omitted, the alphabet is derived from ``file_dictionary``.
    """
    if isinstance(alphabet, TrieAlphabet):
        trie_alphabet = alphabet
    elif alphabet is not None:
        trie_alphabet = TrieAlphabet()
        trie_alphabet.create_alphabet_from_file(alphabet)
    else:
        trie_alphabet = TrieAlphabet()
        trie_alphabet.create_alphabet_from_dictionary(file_dictionary)

    trie = Trie(alphabet=trie_alphabet)
    for word in load_dictionary(file_dictionary):
        trie.add_word(word)

    trie.encode_trie(file_encapsulate)
