"""Unit tests for trie_encoder.loader."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from trie_encoder.loader import load_dictionary


class _FakeHttpResponse:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class TestLoader(unittest.TestCase):
    def test_load_local_valid_words_and_utf8(self) -> None:
        data_file = (
            Path(__file__).resolve().parents[1] / "data" / "spanish_utf8" / "words.txt"
        )
        words = list(load_dictionary(data_file))
        self.assertEqual(words, ["año", "caña", "casa", "niño", "ñandú"])

    def test_rejects_missing_file(self) -> None:
        with self.assertRaises(FileNotFoundError):
            load_dictionary("/nonexistent/path/words.txt")

    def test_rejects_non_txt_extension(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_file = Path(tmp_dir) / "words.csv"
            bad_file.write_text("alpha\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_dictionary(bad_file)

    def test_rejects_invalid_word_characters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_file = Path(tmp_dir) / "words.txt"
            bad_file.write_text("valid\nbad word\n", encoding="utf-8")
            iterator = load_dictionary(bad_file)
            self.assertEqual(next(iterator), "valid")
            with self.assertRaises(ValueError):
                next(iterator)

    def test_rejects_digits_in_word(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_file = Path(tmp_dir) / "words.txt"
            bad_file.write_text("word1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                list(load_dictionary(bad_file))

    def test_rejects_unrecognized_scheme(self) -> None:
        with self.assertRaises(ValueError):
            load_dictionary("ftp://example.com/words.txt")

    def test_github_blob_url_raises_not_implemented(self) -> None:
        with self.assertRaises(NotImplementedError):
            load_dictionary("https://github.com/user/repo/blob/main/words.txt")

    def test_remote_http_requires_txt_suffix(self) -> None:
        with self.assertRaises(ValueError):
            load_dictionary("https://example.com/datasets/words.json")

    def test_remote_http_downloads_and_streams(self) -> None:
        fake_response = _FakeHttpResponse(b"alpha\nbeta\n")
        with patch("trie_encoder.loader.urlopen", return_value=fake_response) as mock_open:
            words = list(load_dictionary("https://example.com/datasets/words.txt"))
        mock_open.assert_called_once_with("https://example.com/datasets/words.txt")
        self.assertEqual(words, ["alpha", "beta"])


if __name__ == "__main__":
    unittest.main()
