import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "main", "python"))
import dns.message
import dns.rrset
from engine.config import DEFAULT_CONFIG
from engine.dns_resolver import DnsOverHttpsResolver


class FakeResponse:
    headers = {"content-type": "application/dns-message"}

    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.calls = 0

    def get(self, *args, **kwargs):
        self.calls += 1
        return self.response


class DnsResolverTests(unittest.TestCase):
    def test_dns_answer_is_cached(self):
        query = dns.message.make_query("example.net", "A")
        answer = dns.message.make_response(query)
        answer.answer.append(dns.rrset.from_text("example.net.", 120, "IN", "A", "203.0.113.10"))
        session = FakeSession(FakeResponse(answer.to_wire()))
        resolver = DnsOverHttpsResolver(DEFAULT_CONFIG, session=session)

        self.assertEqual(resolver.query("example.net"), "203.0.113.10")
        self.assertEqual(resolver.query("example.net"), "203.0.113.10")
        self.assertEqual(session.calls, 1)


if __name__ == "__main__":
    unittest.main()
