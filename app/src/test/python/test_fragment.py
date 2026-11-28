import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "main", "python"))
from engine.fragment import send_fragmented


class FakeSocket:
    def __init__(self):
        self.parts = []

    def sendall(self, data):
        self.parts.append(data)


class FragmentTests(unittest.TestCase):
    def test_empty_payload_sends_nothing(self):
        sock = FakeSocket()
        send_fragmented(b"", sock)
        self.assertEqual(sock.parts, [])

    def test_small_payload_is_sent_once(self):
        payload = b"hello"
        sock = FakeSocket()
        send_fragmented(payload, sock)
        self.assertEqual(sock.parts, [payload])

    def test_large_payload_is_reassembled_without_data_loss(self):
        payload = bytes(range(256)) * 8
        sock = FakeSocket()
        send_fragmented(payload, sock, max_fragments=300, min_fragment_size=16, delay=0)
        self.assertGreater(len(sock.parts), 1)
        self.assertLessEqual(len(sock.parts), 300)
        self.assertTrue(all(sock.parts))
        self.assertEqual(b"".join(sock.parts), payload)

    def test_fragment_settings_are_validated(self):
        with self.assertRaises(ValueError):
            send_fragmented(b"data", FakeSocket(), max_fragments=0)


if __name__ == "__main__":
    unittest.main()
