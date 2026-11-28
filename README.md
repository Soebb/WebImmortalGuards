# Web Immortal Guards

An experimental Android networking utility based on [Mahdi Safarmohammadloo's original Web Immortal Guards](https://github.com/mahdisml/WebImmortalGuards). This repository preserves the original MIT attribution and is being developed as a modular, extensible Android application.

> **Important:** This is not a VPN service. It does not route traffic through a remote VPN server and does not hide or change your public IP address. Android's `VpnService` API is used to configure a local HTTP proxy. Not every Android app necessarily honors that proxy configuration.

## Current direction

The goal is to keep the application simple while allowing its network engine to grow independently:

- Kotlin + Jetpack Compose for the Android application and controls.
- Chaquopy to run the Python networking engine on-device.
- A loopback-only HTTP CONNECT proxy.
- DNS-over-HTTPS resolution with an offline bootstrap address and an expiring DNS cache.
- A bounded, adaptive first-payload fragmentation strategy.
- Separate engine modules so DNS, proxy handling, and fragmentation can evolve independently.

## Engine layout

```text
app/src/main/
├── java/dev/mahdisml/webimmortalguards/
│   ├── MainActivity.kt
│   ├── net/                 # Android VpnService and Python bridge
│   └── ui/                  # Compose UI and view model
└── python/
    ├── smlwb.py             # Chaquopy entry point and local proxy
    └── engine/
        ├── config.py        # Validated engine defaults
        ├── dns_resolver.py  # DoH + TTL-aware cache
        └── fragment.py      # Adaptive payload fragmentation
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the current design and planned stages.

## Development and tests

The Python engine targets the Python 3.11 runtime bundled by Chaquopy. The standalone unit tests can be run with a regular Python installation:

```bash
python -m pip install dnspython requests
python -m unittest discover -s app/src/test/python -v
python -m compileall -q app/src/main/python
```

GitHub Actions runs these checks for feature branches and pull requests.

## Limitations

- The current DoH resolver requests IPv4 A records; IPv6 DNS resolution is not implemented yet.
- The configured resolver needs a bootstrap IP so the app can reach it before normal DNS resolution is available.
- Fragmentation is a transport experiment, not a guarantee of bypassing any particular network restriction.
- The local HTTP proxy only handles HTTP proxy requests and HTTPS CONNECT tunnels; it is not a general-purpose VPN tunnel.
- Use only where lawful and only when needed. Network behavior varies by carrier, network, and destination.

## Attribution and license

The original application is licensed under the MIT License. See [LICENSE](LICENSE) and retain the original copyright notice when redistributing derived work.
