"""Unit tests for trie_encoder.alphabet."""

from pathlib import Path
import tempfile
import unittest

from trie_encoder.alphabet import TrieAlphabet


class TestTrieAlphabet(unittest.TestCase):
    def test_create_alphabet_from_dictionary(self) -> None:
        words_file = (
            Path(__file__).resolve().parents[1] / "data" / "basic_english" / "words.txt"
        )
        alpha = TrieAlphabet()
        self.assertTrue(alpha.empty)
        self.assertEqual(alpha.get_alphabet(), "")

        alpha.create_alphabet_from_dictionary(words_file)
        self.assertFalse(alpha.empty)
        self.assertEqual(alpha.get_alphabet(), "ABCDEGORSTZ")
        self.assertTrue(alpha.is_in_alphabet("c"))
        self.assertTrue(alpha.is_in_alphabet("Z"))
        self.assertFalse(alpha.is_in_alphabet("x"))

    def test_create_alphabet_from_file(self) -> None:
        alpha_file = (
            Path(__file__).resolve().parents[1] / "data" / "spanish_utf8" / "alphabet.txt"
        )
        alpha = TrieAlphabet()
        alpha.create_alphabet_from_file(alpha_file)
        self.assertFalse(alpha.empty)
        self.assertTrue(alpha.is_in_alphabet("ñ"))
        self.assertTrue(alpha.is_in_alphabet("Ñ"))
        self.assertTrue(alpha.is_in_alphabet("ú"))

    def test_cannot_reinitialize_non_empty_alphabet(self) -> None:
        alpha = TrieAlphabet()
        alpha.create_alphabet_from_string("abc")
        with self.assertRaises(RuntimeError):
            alpha.create_alphabet_from_string("xyz")

    def test_is_in_alphabet_requires_initialized_alphabet(self) -> None:
        alpha = TrieAlphabet()
        with self.assertRaises(RuntimeError):
            alpha.is_in_alphabet("a")

    def test_create_alphabet_from_file_rejects_multi_char_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_file = Path(tmp_dir) / "alpha.txt"
            bad_file.write_text("a\nbc\n", encoding="utf-8")
            alpha = TrieAlphabet()
            with self.assertRaises(ValueError):
                alpha.create_alphabet_from_file(bad_file)


if __name__ == "__main__":
    unittest.main()
