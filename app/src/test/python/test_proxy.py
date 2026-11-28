import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "main", "python"))
from smlwb import extract_server_name_and_port


class ProxyParsingTests(unittest.TestCase):
    def test_ipv4_or_hostname_authority(self):
        self.assertEqual(
            extract_server_name_and_port(b"CONNECT example.com:443 HTTP/1.1\r\n\r\n"),
            ("example.com", 443),
        )

    def test_bracketed_ipv6_authority(self):
        self.assertEqual(
            extract_server_name_and_port(b"CONNECT [2001:db8::1]:8443 HTTP/1.1\r\n\r\n"),
            ("2001:db8::1", 8443),
        )

    def test_invalid_port_is_rejected(self):
        with self.assertRaises(ValueError):
            extract_server_name_and_port(b"CONNECT example.com:70000 HTTP/1.1\r\n\r\n")


if __name__ == "__main__":
    unittest.main()
