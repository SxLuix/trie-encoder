"""Unit tests for trie_encoder.trie and trie_encoder.main."""

from pathlib import Path
import tempfile
import unittest

from trie_encoder import Trie, TrieAlphabet, TrieEncoding, encapsulate, load_dictionary


class TestTrieAndEncapsulate(unittest.TestCase):
    def test_add_word_and_search(self) -> None:
        trie = Trie("acrt")
        self.assertTrue(trie.add_word("cat"))
        self.assertTrue(trie.add_word("car"))
        self.assertTrue(trie.add_word("ca"))
        self.assertFalse(trie.add_word("CAT"))
        self.assertFalse(trie.add_word(""))

        self.assertTrue(trie.search("cat"))
        self.assertTrue(trie.search("CAR"))
        self.assertTrue(trie.search("ca"))
        self.assertFalse(trie.search("c"))
        self.assertFalse(trie.search("cats"))
        self.assertFalse(trie.search("dog"))

    def test_add_word_rejects_out_of_alphabet_chars(self) -> None:
        trie = Trie("abc")
        with self.assertRaises(ValueError):
            trie.add_word("cabz")

    def test_encode_and_decode_roundtrip_and_format(self) -> None:
        trie = Trie("acrt")
        for word in ("cat", "car", "ca"):
            trie.add_word(word)

        with tempfile.TemporaryDirectory() as tmp_dir:
            out_file = Path(tmp_dir) / "test.trie"
            self.assertTrue(trie.encode_trie(out_file))

            lines = out_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "261129")
            self.assertEqual(lines[1], "ACRT")
            self.assertEqual(lines[-1], "99")
            self.assertTrue(all(len(line) <= 80 for line in lines))

            decoded = Trie.from_encoded_file(out_file)
            self.assertTrue(decoded.search("ca"))
            self.assertTrue(decoded.search("car"))
            self.assertTrue(decoded.search("cat"))
            self.assertFalse(decoded.search("c"))
            self.assertFalse(decoded.search("cart"))

    def test_80_char_line_wrapping_and_custom_encoding(self) -> None:
        encoding = TrieEncoding()
        encoding.change_version({"GO_DOWN": ">", "GO_UP": "<", "IS_WORD": "*", "EOT": "$", "VERSION": 2})

        alphabet = TrieAlphabet()
        alphabet.create_alphabet_from_string("abcdefghijklmnopqrstuvwxyz")
        trie = Trie(alphabet=alphabet, encoding=encoding)
        trie.add_word("supercalifragilisticexpialidocious")
        trie.add_word("super")
        trie.add_word("alphabet")

        with tempfile.TemporaryDirectory() as tmp_dir:
            out_file = Path(tmp_dir) / "wrapped.trie"
            trie.encode_trie(out_file)

            lines = out_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "2")
            self.assertEqual(lines[-1], "$")
            self.assertTrue(any(len(line) == 80 for line in lines[2:-1]))
            self.assertTrue(all(len(line) <= 80 for line in lines))

            decoded = Trie.from_encoded_file(out_file, encoding=encoding)
            self.assertTrue(decoded.search("supercalifragilisticexpialidocious"))
            self.assertTrue(decoded.search("super"))
            self.assertTrue(decoded.search("alphabet"))
            self.assertFalse(decoded.search("supercal"))

    def test_encapsulate_end_to_end_utf8(self) -> None:
        data_dir = Path(__file__).resolve().parents[1] / "data" / "spanish_utf8"
        words_file = data_dir / "words.txt"
        alpha_file = data_dir / "alphabet.txt"

        with tempfile.TemporaryDirectory() as tmp_dir:
            out_file = Path(tmp_dir) / "spanish.trie"
            encapsulate(words_file, out_file, alphabet=alpha_file)

            decoded = Trie.from_encoded_file(out_file)
            for word in load_dictionary(words_file):
                self.assertTrue(decoded.search(word))
            self.assertFalse(decoded.search("perro"))


if __name__ == "__main__":
    unittest.main()
