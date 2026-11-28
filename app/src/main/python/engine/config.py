"""Validated engine configuration and selectable built-in profiles."""
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class EngineConfig:
    listen_host: str = "127.0.0.1"
    listen_port: int = 4525
    doh_url: str = "https://sky.rethinkdns.com/?dns="
    offline_dns: tuple = (("sky.rethinkdns.com", "172.67.162.27"),)
    socket_timeout: float = 21.0
    max_fragments: int = 300
    min_fragment_size: int = 16
    fragment_delay: float = 0.001
    dns_cache_fallback_ttl: int = 60
    dns_cache_max_ttl: int = 3600
    backlog: int = 128

    def __post_init__(self):
        if not (1 <= self.listen_port <= 65535):
            raise ValueError("listen_port must be between 1 and 65535")
        if self.max_fragments < 1:
            raise ValueError("max_fragments must be at least 1")
        if self.min_fragment_size < 1:
            raise ValueError("min_fragment_size must be at least 1")
        if self.socket_timeout <= 0:
            raise ValueError("socket_timeout must be positive")
        if self.fragment_delay < 0:
            raise ValueError("fragment_delay cannot be negative")


DEFAULT_CONFIG = EngineConfig()

DNS_PROVIDERS = {
    "rethinkdns": (
        "https://sky.rethinkdns.com/?dns=",
        (("sky.rethinkdns.com", "172.67.162.27"),),
    ),
    "cloudflare": (
        "https://cloudflare-dns.com/dns-query?dns=",
        (("cloudflare-dns.com", "1.1.1.1"),),
    ),
    "google": (
        "https://dns.google/dns-query?dns=",
        (("dns.google", "8.8.8.8"),),
    ),
}

FRAGMENT_PROFILES = {
    "auto": (300, 16, 0.001),
    "balanced": (128, 32, 0.001),
    "compatibility": (48, 64, 0.0),
}


def config_from_json(settings_json):
    settings = json.loads(settings_json or "{}")
    if not isinstance(settings, dict):
        raise ValueError("Engine settings must be a JSON object")

    provider = settings.get("dnsProvider", "rethinkdns")
    profile = settings.get("fragmentProfile", "auto")
    if provider not in DNS_PROVIDERS:
        raise ValueError("Unsupported DNS provider")
    if profile not in FRAGMENT_PROFILES:
        raise ValueError("Unsupported fragmentation profile")

    doh_url, offline_dns = DNS_PROVIDERS[provider]
    max_fragments, min_fragment_size, fragment_delay = FRAGMENT_PROFILES[profile]
    return EngineConfig(
        listen_host=DEFAULT_CONFIG.listen_host,
        listen_port=DEFAULT_CONFIG.listen_port,
        doh_url=doh_url,
        offline_dns=offline_dns,
        socket_timeout=DEFAULT_CONFIG.socket_timeout,
        max_fragments=max_fragments,
        min_fragment_size=min_fragment_size,
        fragment_delay=fragment_delay,
        dns_cache_fallback_ttl=DEFAULT_CONFIG.dns_cache_fallback_ttl,
        dns_cache_max_ttl=DEFAULT_CONFIG.dns_cache_max_ttl,
        backlog=DEFAULT_CONFIG.backlog,
    )
