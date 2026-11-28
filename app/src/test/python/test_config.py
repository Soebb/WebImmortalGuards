import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "main", "python"))
from engine.config import config_from_json


class EngineConfigTests(unittest.TestCase):
    def test_default_profile_uses_rethinkdns_and_auto_fragmentation(self):
        config = config_from_json("{}")
        self.assertIn("sky.rethinkdns.com", config.doh_url)
        self.assertEqual(config.max_fragments, 300)

    def test_cloudflare_balanced_profile(self):
        config = config_from_json('{"dnsProvider":"cloudflare","fragmentProfile":"balanced"}')
        self.assertIn("cloudflare-dns.com", config.doh_url)
        self.assertEqual(dict(config.offline_dns)["cloudflare-dns.com"], "1.1.1.1")
        self.assertEqual(config.max_fragments, 128)

    def test_unknown_profile_is_rejected(self):
        with self.assertRaises(ValueError):
            config_from_json('{"fragmentProfile":"untrusted"}')


if __name__ == "__main__":
    unittest.main()
