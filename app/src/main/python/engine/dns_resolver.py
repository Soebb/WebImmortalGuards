"""DNS-over-HTTPS resolver with offline bootstrap and TTL-aware cache."""
import base64
import threading
import time

import dns.message
import dns.rdatatype
import requests


class DnsOverHttpsResolver:
    def __init__(self, config, proxy_url=None, session=None):
        self.config = config
        self.session = session or requests.Session()
        self.proxies = {"https": proxy_url} if proxy_url else None
        self.offline_dns = dict(config.offline_dns)
        self._cache = {}
        self._lock = threading.RLock()

    def clear_cache(self):
        with self._lock:
            self._cache.clear()

    def query(self, hostname):
        hostname = hostname.rstrip(".").lower()
        offline_ip = self.offline_dns.get(hostname)
        if offline_ip:
            return offline_ip

        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(hostname)
            if cached and cached[1] > now:
                return cached[0]
            if cached:
                self._cache.pop(hostname, None)

        query = dns.message.make_query(hostname, "A")
        wire = query.to_wire()
        encoded = base64.urlsafe_b64encode(wire).decode("ascii").rstrip("=")
        url = self.config.doh_url + encoded
        params = {"type": "A", "ct": "application/dns-message"}
        response = self.session.get(
            url,
            params=params,
            headers={"Accept": "application/dns-message"},
            proxies=self.proxies,
            timeout=self.config.socket_timeout,
        )
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").lower()
        if "application/dns-message" not in content_type:
            raise ValueError("DoH resolver returned an unexpected content type")

        answer = dns.message.from_wire(response.content)
        for rrset in answer.answer:
            if rrset.rdtype != dns.rdatatype.A or not len(rrset):
                continue
            address = rrset[0].address
            ttl = rrset.ttl or self.config.dns_cache_fallback_ttl
            ttl = max(1, min(int(ttl), self.config.dns_cache_max_ttl))
            with self._lock:
                self._cache[hostname] = (address, time.monotonic() + ttl)
            return address
        return None
