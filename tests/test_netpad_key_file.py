"""The netpad key file: what write_key puts on disk and who may read it."""
import os
import stat
import sys
import tempfile
import unittest

from netpad.protocol import KEY_LEN, load_key, new_key, write_key


class KeyFileTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.path = os.path.join(self._dir.name, "netpad.key")

    def test_round_trip(self):
        key = write_key(self.path)
        self.assertEqual(len(key), KEY_LEN)
        self.assertEqual(load_key(self.path), key)

    def test_writes_the_given_key_as_one_hex_line(self):
        key = new_key()
        self.assertEqual(write_key(self.path, key), key)
        with open(self.path, "rb") as fh:
            self.assertEqual(fh.read(), (key.hex() + os.linesep).encode("ascii"))

    def test_overwrites_an_existing_file_completely(self):
        with open(self.path, "w", encoding="ascii") as fh:
            fh.write("f" * 500 + "\n")
        key = write_key(self.path)
        self.assertEqual(load_key(self.path), key)

    @unittest.skipIf(sys.platform == "win32", "Windows has no owner-only mode bits")
    def test_new_file_is_owner_only(self):
        old = os.umask(0)
        self.addCleanup(os.umask, old)
        write_key(self.path)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    @unittest.skipIf(sys.platform == "win32", "Windows has no owner-only mode bits")
    def test_existing_wide_file_is_narrowed(self):
        with open(self.path, "w", encoding="ascii") as fh:
            fh.write("old\n")
        os.chmod(self.path, 0o644)
        write_key(self.path)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
