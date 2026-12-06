"""In-memory rate limiter: a fixed one-minute window per (client, bucket) (D-033).

Each request falls into one bucket:
- "sign_in": POST /auth/session (stops guessing the access code);
- "heavy":   uploads, analysis, narratives and demo reset (CPU, disk or LLM cost);
- "default": everything else.

Limits:
- The counts live in this process's memory. With several server processes each
  keeps its own counts, and a restart clears them. That is fine for one small demo
  instance; a shared store (Redis) would be needed for more.
- The client is identified by its IP address as the server sees it. Behind a host's
  proxy, uvicorn must run with --proxy-headers so that is the visitor's address.
- IPv6 addresses are counted per /64 block: one home or server usually gets a whole
  /64 (18 quintillion addresses), so counting single addresses would let one person
  get a fresh limit with every request.
- There is no shared limit across all clients: it would let anyone lock everybody
  out by sending wrong codes, and the long random access code (16+ characters,
  about 95 bits) already makes guessing hopeless even from millions of addresses.
"""

import ipaddress
import re
import threading
import time
from dataclasses import dataclass, field

WINDOW_SECONDS = 60
# Drop finished windows once the table holds this many entries, so memory stays small.
CLEANUP_AT = 10_000

HEAVY_POST = re.compile(r"/(imports|documents|analyze|narrative|demo/reset)$")


IPV6_GROUP_PREFIX = 64


def client_key(host: str | None) -> str:
    """The key a client is counted under: IPv4 as is, IPv6 by its /64 block."""
    if not host:
        return "unknown"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host  # not an IP (for example the test client's "testclient")
    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped:  # ::ffff:1.2.3.4 is really an IPv4 client
            return str(address.ipv4_mapped)
        network = ipaddress.IPv6Network(f"{address}/{IPV6_GROUP_PREFIX}", strict=False)
        return str(network)
    return str(address)


def bucket_for(method: str, path: str) -> str:
    if method == "POST" and path.endswith("/auth/session"):
        return "sign_in"
    if method == "POST" and HEAVY_POST.search(path):
        return "heavy"
    return "default"


@dataclass
class Decision:
    allowed: bool
    retry_after: int = 0  # seconds until the window resets (when refused)


@dataclass
class RateLimiter:
    limits: dict[str, int]
    clock: object = time.monotonic  # replaced in tests
    _counts: dict[tuple[str, str], tuple[int, int]] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def check(self, client: str, bucket: str) -> Decision:
        limit = self.limits.get(bucket, self.limits["default"])
        now = self.clock()
        window = int(now // WINDOW_SECONDS)
        key = (client, bucket)
        with self._lock:
            if len(self._counts) >= CLEANUP_AT:
                self._counts = {k: v for k, v in self._counts.items() if v[0] == window}
            seen_window, count = self._counts.get(key, (window, 0))
            if seen_window != window:
                count = 0
            if count >= limit:
                retry = int((window + 1) * WINDOW_SECONDS - now) + 1
                return Decision(allowed=False, retry_after=retry)
            self._counts[key] = (window, count + 1)
            return Decision(allowed=True)
