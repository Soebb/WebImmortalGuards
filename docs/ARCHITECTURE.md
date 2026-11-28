# Architecture and development plan

## Current runtime flow

1. The Android app requests the system VPN permission and starts its foreground service.
2. Android's `VpnService` configures a local HTTP proxy at `127.0.0.1:4525`.
3. Chaquopy starts `smlwb.main()` in the embedded Python runtime.
4. The Python proxy accepts HTTP CONNECT requests, resolves hostnames through the DoH resolver, and opens the destination TCP connection.
5. The first client payload is sent through the bounded fragmentation helper; subsequent payloads are forwarded normally.

The proxy listener is deliberately bound to loopback only. It should not be exposed to the LAN.

## Python modules

- `engine/config.py`: immutable, validated defaults shared by engine components.
- `engine/dns_resolver.py`: DNS-over-HTTPS wire-format queries, offline bootstrap mapping, and TTL-aware in-memory cache.
- `engine/fragment.py`: safe fragmentation that never asks for more split points than the payload contains.
- `smlwb.py`: compatibility entry point called by the existing Kotlin/Chaquopy bridge.

## Reliability decisions in the first refactor

- Fragment count is capped and scales with payload length. Small payloads are sent without artificial splitting.
- DNS cache entries expire using the TTL from the DNS response, with bounded fallback values.
- Resolver failures return a clear proxy failure instead of attempting to connect to a null address.
- HTTP CONNECT authority parsing handles bracketed IPv6 literals; IPv6 destination sockets and AAAA lookups remain future work.
- The local listener binds to `127.0.0.1`, not all network interfaces.
- Socket cleanup is performed on both upstream and downstream paths.

## Planned stages

### Stage 1 — Engine foundation
- [x] Separate configuration, DNS resolver, and fragmentation modules.
- [x] Fix small-payload fragmentation failures.
- [x] Add TTL-aware DNS caching.
- [x] Restrict the local proxy listener to loopback.
- [x] Add Python unit tests and CI checks.

### Stage 2 — Android settings and engine bridge
- [ ] Persist resolver and fragmentation profile selections in Android DataStore.
- [ ] Pass a validated settings snapshot from Kotlin to Python before the proxy starts.
- [ ] Add Auto / Balanced / Compatibility profiles with conservative defaults.
- [ ] Keep the existing one-switch home screen simple.

### Stage 3 — Diagnostics and resilience
- [ ] Add structured engine status and useful error reporting to the Android UI.
- [ ] Add resolver latency and reachability tests.
- [ ] Add bounded connection lifecycle management and graceful service shutdown.
- [ ] Add tests for DNS cache expiry, HTTP CONNECT parsing, and proxy error paths.

### Stage 4 — Extensible transport layer
- [ ] Define a transport interface so new connection strategies can be added without rewriting the UI.
- [ ] Evaluate optional transport backends independently and document their limitations.
- [ ] Do not describe the app as a VPN or promise IP masking unless a real remote tunnel is implemented.

## Security and scope

The application is a local proxy utility. It does not provide anonymity, encryption beyond the destination TLS session, or a remote VPN exit. DNS-over-HTTPS protects the DNS request to the selected resolver, but it does not conceal the destination IP from the network. Fragmentation is best-effort and network-dependent; it is not a universal censorship-bypass mechanism.
