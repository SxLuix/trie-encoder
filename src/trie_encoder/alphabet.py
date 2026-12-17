"""Alphabet construction, normalization, and membership validation."""

from pathlib import Path

from .loader import load_dictionary


class TrieAlphabet:
    """Manages an immutable-once-loaded set of uppercase UTF-8 alphabet characters."""

    empty: bool
    alphabet: set[str]

    def __init__(self) -> None:
        self.empty = True
        self.alphabet = set()

    def create_alphabet_from_dictionary(self, file: Path | str) -> None:
        """Populate the alphabet from all UTF-8 characters in a word-per-line file."""
        if not self.empty:
            raise RuntimeError("Alphabet is already initialized.")

        letters: set[str] = set()
        for word in load_dictionary(file):
            for ch in word:
                letters.add(ch.upper())

        if not letters:
            raise ValueError(f"Dictionary file produced an empty alphabet: {file}")

        self.alphabet = letters
        self.empty = False

    def create_alphabet_from_file(self, file: Path | str) -> None:
        """Populate the alphabet from a file containing one UTF-8 letter per line."""
        if not self.empty:
            raise RuntimeError("Alphabet is already initialized.")

        letters: set[str] = set()
        for entry in load_dictionary(file):
            if len(entry) != 1:
                raise ValueError(
                    f"Expected one letter per line in alphabet file {file}, got {entry!r}"
                )
            letters.add(entry.upper())

        if not letters:
            raise ValueError(f"Alphabet file is empty: {file}")

        self.alphabet = letters
        self.empty = False

    def create_alphabet_from_string(self, letters: str) -> None:
        """Populate the alphabet from a string of alphabetic UTF-8 characters."""
        if not self.empty:
            raise RuntimeError("Alphabet is already initialized.")

        parsed: set[str] = set()
        for ch in letters:
            if not ch.isalpha():
                raise ValueError(f"Invalid alphabet character: {ch!r}")
            parsed.add(ch.upper())

        if not parsed:
            raise ValueError("Alphabet string cannot be empty.")

        self.alphabet = parsed
        self.empty = False

    def is_in_alphabet(self, letter: str) -> bool:
        """Return whether ``letter`` belongs to the initialized alphabet."""
        if self.empty:
            raise RuntimeError("Alphabet is empty; initialize it before querying.")
        return len(letter) == 1 and letter.upper() in self.alphabet

    def get_alphabet(self) -> str:
        """Return the sorted alphabet characters concatenated as a single string."""
        if self.empty:
            return ""
        return "".join(sorted(self.alphabet))
