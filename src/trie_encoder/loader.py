"""Dictionary source validation and streaming word loader."""

from collections.abc import Iterator
import os
from pathlib import Path
import tempfile
from urllib.parse import urlparse
from urllib.request import urlopen


def load_dictionary(file_source: Path | str) -> Iterator[str]:
    """Load a ``.txt`` dictionary containing one word per line.

    Supports local file paths and (WIP) HTTP ``.txt`` URLs. GitHub ``blob``
    URLs are not yet supported.

    Args:
        file_source: Local path or remote URL to a ``.txt`` dictionary file.

    Returns:
        An iterator yielding validated word strings from the dictionary.

    Raises:
        FileNotFoundError: If a local dictionary file does not exist.
        PermissionError: If a local dictionary file is not readable.
        NotImplementedError: If ``file_source`` is a GitHub blob URL.
        ValueError: If the source format, extension, or word content is invalid.
    """
    if isinstance(file_source, str) and "://" in file_source:
        parsed = urlparse(file_source)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"Unrecognized dictionary source: {file_source}")

        if parsed.netloc == "github.com" and "/blob/" in parsed.path:
            raise NotImplementedError("GitHub repository blob URLs are not yet supported.")

        if not parsed.path.lower().endswith(".txt"):
            raise ValueError(f"Remote dictionary source must be a .txt file: {file_source}")

        return _load_dictionary_from_http(file_source)

    local_file = Path(file_source)
    _check_file_correctness(local_file)
    return _load_dictionary_from_local(local_file)


def _load_dictionary_from_http(url: str) -> Iterator[str]:
    """Download a remote ``.txt`` dictionary to a temporary file and stream it."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / "dictionary.txt"
        with urlopen(url) as response, tmp_path.open("wb") as handle:
            handle.write(response.read())

        _check_file_correctness(tmp_path)
        yield from _load_dictionary_from_local(tmp_path)


def _load_dictionary_from_local(local_file: Path) -> Iterator[str]:
    """Stream and validate words line by line from a local ``.txt`` file.

    Each line must contain a single non-empty word made strictly of Unicode
    alphabetic characters (no spaces, digits, or punctuation).
    """
    with local_file.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            word = raw_line.rstrip("\r\n")
            if not word or not word.isalpha():
                raise ValueError(
                    f"Invalid word on line {line_number} of {local_file}: {word!r}"
                )
            yield word


def _check_file_correctness(local_file: Path) -> None:
    """Validate that ``local_file`` exists, is readable, and has a ``.txt`` extension."""
    if not local_file.exists():
        raise FileNotFoundError(f"Dictionary file does not exist: {local_file}")
    if not local_file.is_file():
        raise ValueError(f"Dictionary path is not a file: {local_file}")
    if not os.access(local_file, os.R_OK):
        raise PermissionError(f"Dictionary file is not readable: {local_file}")
    if local_file.suffix.lower() != ".txt":
        raise ValueError(f"Dictionary file must have a .txt extension: {local_file}")
