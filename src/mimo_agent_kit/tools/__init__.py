"""Demo tools that hit only fully-public APIs (no API keys required).

These are intentionally minimal — they exist to demonstrate how to register
real tools with the kit. Production deployments should add their own tools
that hit private data sources, KOL feeds, on-chain providers, etc.
"""

from . import binance_public, defillama, polymarket  # noqa: F401  (registers tools)
