"""Trie data structure and depth-first text encoding/decoding."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .alphabet import TrieAlphabet

_LINE_WIDTH = 80


class TrieNode:
    """Single node within a prefix trie."""

    value: str
    children: dict[str, "TrieNode"]
    parent: "TrieNode | None"
    is_word: bool

    def __init__(
        self,
        value: str,
        parent: "TrieNode | None" = None,
        is_word: bool = False,
    ) -> None:
        self.value = value
        self.children = {}
        self.parent = parent
        self.is_word = is_word


@dataclass
class TrieEncoding:
    """Marker symbols and version metadata for serialized trie files."""

    GO_DOWN: int | str = 0
    GO_UP: int | str = 1
    IS_WORD: int | str = 2
    EOT: int | str = 99
    VERSION: int = 261129

    def change_version(self, code: dict[str, Any]) -> None:
        """Update encoding markers and version from a configuration mapping."""
        self.GO_DOWN = code.get("GO_DOWN", self.GO_DOWN)
        self.GO_UP = code.get("GO_UP", self.GO_UP)
        self.IS_WORD = code.get("IS_WORD", self.IS_WORD)
        self.EOT = code.get("EOT", self.EOT)
        self.VERSION = code.get("VERSION", self.VERSION)


class Trie:
    """Prefix trie validated against a :class:`TrieAlphabet` with DFS serialization."""

    _alphabet: TrieAlphabet | None
    _trie_root: TrieNode
    _encoding: TrieEncoding

    def __init__(
        self,
        alphabet: TrieAlphabet | str | None = None,
        encoding: TrieEncoding | None = None,
    ) -> None:
        self._trie_root = TrieNode(value="", parent=None, is_word=False)
        self._alphabet = None
        self._encoding = encoding if encoding is not None else TrieEncoding()
        if alphabet is not None:
            self.add_alphabet(alphabet)

    def add_alphabet(self, alphabet: TrieAlphabet | str) -> None:
        """Assign a :class:`TrieAlphabet` or string of letters to this trie."""
        if isinstance(alphabet, TrieAlphabet):
            self._alphabet = alphabet
        elif isinstance(alphabet, str):
            alpha = TrieAlphabet()
            if alphabet:
                alpha.create_alphabet_from_string(alphabet)
            self._alphabet = alpha
        else:
            raise TypeError(f"Expected TrieAlphabet or str, got {type(alphabet).__name__}")

    def add_word(self, new_word: str) -> bool:
        """Insert ``new_word`` into the trie.

        Returns ``True`` if the word was newly added, ``False`` if ``new_word`` is
        empty or already existed in the trie.
        """
        if self._alphabet is None or self._alphabet.empty:
            raise RuntimeError("Trie alphabet must be initialized before adding words.")

        if not new_word:
            return False

        normalized = new_word.upper()
        for ch in normalized:
            if not self._alphabet.is_in_alphabet(ch):
                raise ValueError(
                    f"Character {ch!r} in word {new_word!r} is not in the trie alphabet."
                )

        current_node = self._trie_root
        for ch in normalized:
            child = current_node.children.get(ch)
            if child is None:
                child = TrieNode(value=ch, parent=current_node, is_word=False)
                current_node.children[ch] = child
            current_node = child

        if current_node.is_word:
            return False

        current_node.is_word = True
        return True

    def search(self, word: str) -> bool:
        """Return whether ``word`` is a valid, complete word present in the trie."""
        if self._alphabet is None or self._alphabet.empty:
            raise RuntimeError("Trie alphabet must be initialized before searching.")

        if not word:
            return False

        normalized = word.upper()
        current_node = self._trie_root
        for ch in normalized:
            if not self._alphabet.is_in_alphabet(ch):
                return False
            child = current_node.children.get(ch)
            if child is None:
                return False
            current_node = child

        return current_node.is_word

    def _validated_markers(self) -> tuple[str, str, str, str]:
        """Return stringified encoding markers after verifying they do not collide."""
        go_down = str(self._encoding.GO_DOWN)
        go_up = str(self._encoding.GO_UP)
        is_word = str(self._encoding.IS_WORD)
        eot = str(self._encoding.EOT)

        for name, token in (("GO_DOWN", go_down), ("GO_UP", go_up), ("IS_WORD", is_word)):
            if len(token) != 1:
                raise ValueError(f"Encoding marker {name} must be a single character, got {token!r}")

        if len({go_down, go_up, is_word}) != 3 or eot in {go_down, go_up, is_word}:
            raise ValueError("Encoding markers GO_DOWN, GO_UP, IS_WORD, and EOT must be distinct.")

        if self._alphabet is not None and not self._alphabet.empty:
            for marker in (go_down, go_up, is_word):
                if marker in self._alphabet.alphabet:
                    raise ValueError(
                        f"Encoding marker {marker!r} collides with an alphabet character."
                    )

        return go_down, go_up, is_word, eot

    def encode_trie(self, file_output: Path | str) -> bool:
        """Serialize the trie to ``file_output`` using depth-first traversal."""
        if self._alphabet is None or self._alphabet.empty:
            raise RuntimeError("Trie alphabet must be initialized before encoding.")

        go_down, go_up, is_word, eot = self._validated_markers()
        alphabet_str = self._alphabet.get_alphabet()

        tokens: list[str] = []
        # Stack entries: (node, entered_flag) for iterative deterministic DFS.
        stack: list[tuple[TrieNode, bool]] = [
            (self._trie_root.children[key], False)
            for key in sorted(self._trie_root.children, reverse=True)
        ]

        while stack:
            node, visited = stack.pop()
            if not visited:
                tokens.append(go_down)
                tokens.append(node.value)
                if node.is_word:
                    tokens.append(is_word)
                stack.append((node, True))
                for key in sorted(node.children, reverse=True):
                    stack.append((node.children[key], False))
            else:
                tokens.append(go_up)

        stream = "".join(tokens)
        lines: list[str] = [str(self._encoding.VERSION)]
        lines.extend(
            alphabet_str[i : i + _LINE_WIDTH] for i in range(0, len(alphabet_str), _LINE_WIDTH)
        )
        if stream:
            lines.extend(
                stream[i : i + _LINE_WIDTH] for i in range(0, len(stream), _LINE_WIDTH)
            )
        lines.append(eot)

        output_path = Path(file_output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return True

    def decode_trie(self, file: Path | str) -> None:
        """Load and reconstruct this trie from an encoded file written by ``encode_trie``."""
        input_path = Path(file)
        if not input_path.exists() or not input_path.is_file():
            raise FileNotFoundError(f"Encoded trie file does not exist: {input_path}")

        raw_lines = input_path.read_text(encoding="utf-8").splitlines()
        if len(raw_lines) < 3:
            raise ValueError(f"Encoded trie file is incomplete: {input_path}")

        version_line = raw_lines[0].strip()
        if version_line != str(self._encoding.VERSION):
            raise ValueError(
                f"Unsupported trie encoding version {version_line!r}; "
                f"expected {self._encoding.VERSION!r}"
            )

        go_down, go_up, is_word, eot = self._validated_markers()

        idx = 1
        alphabet_parts: list[str] = []
        while idx < len(raw_lines):
            line = raw_lines[idx]
            if line == eot or (line and line[0] == go_down):
                break
            alphabet_parts.append(line)
            idx += 1

        alphabet_str = "".join(alphabet_parts)
        alphabet = TrieAlphabet()
        alphabet.create_alphabet_from_string(alphabet_str)

        body_parts: list[str] = []
        found_eot = False
        while idx < len(raw_lines):
            line = raw_lines[idx]
            idx += 1
            if line == eot:
                found_eot = True
                break
            body_parts.append(line)

        if not found_eot:
            raise ValueError(f"Encoded trie file missing EOT marker {eot!r}: {input_path}")

        stream = "".join(body_parts)
        root = TrieNode(value="", parent=None, is_word=False)
        current = root
        pos = 0
        stream_len = len(stream)

        while pos < stream_len:
            token = stream[pos]
            if token == go_down:
                pos += 1
                if pos >= stream_len:
                    raise ValueError("Unexpected end of encoded stream after GO_DOWN marker.")
                ch = stream[pos]
                if not alphabet.is_in_alphabet(ch):
                    raise ValueError(f"Decoded character {ch!r} is not in trie alphabet.")
                child = TrieNode(value=ch, parent=current, is_word=False)
                current.children[ch] = child
                current = child
                pos += 1
            elif token == is_word:
                if current is root:
                    raise ValueError("Encountered IS_WORD marker at trie root.")
                current.is_word = True
                pos += 1
            elif token == go_up:
                if current.parent is None:
                    raise ValueError("Encountered GO_UP marker past trie root.")
                current = current.parent
                pos += 1
            else:
                raise ValueError(f"Unexpected token {token!r} at stream position {pos}.")

        if current is not root:
            raise ValueError("Encoded trie stream ended before returning to root.")

        self._alphabet = alphabet
        self._trie_root = root

    @classmethod
    def from_encoded_file(
        cls,
        file: Path | str,
        encoding: TrieEncoding | None = None,
    ) -> "Trie":
        """Create and return a :class:`Trie` decoded from ``file``."""
        trie = cls(encoding=encoding)
        trie.decode_trie(file)
        return trie
