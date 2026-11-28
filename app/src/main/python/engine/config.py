"""Central, validated configuration for the local proxy engine."""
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
