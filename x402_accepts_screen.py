#!/usr/bin/env python3
"""Buyer-side screen for x402 payment offers (``accepts``).

Some offers in a 402 response cannot actually be signed by a standard
client. The motivating case: batched-settlement offers carrying
``extra.name == "GatewayWalletBatched"`` use long-lived (7-day)
signatures that the gateway rejects when they come from a standard
client, so signing one fails at settlement time instead of at
selection time. Screen those accepts out *before* selection/signing,
and fail clearly when nothing usable remains instead of signing an
offer that is known to be rejected.

The screen is capability-based, not vendor-based: ``BLOCKED_NAMES``
holds the ``extra.name`` values a standard client cannot sign. Extend
it (or pass ``blocked_names=``) as you discover other offer types your
client cannot honour. Matching is case- and whitespace-insensitive.

Accepts may be plain dicts (parsed JSON) or SDK objects with an
``extra`` attribute (dict or object with a ``name`` attribute).

Standard library only.
"""

BLOCKED_NAMES = frozenset({"gatewaywalletbatched"})


class NoUsableAccepts(Exception):
    """Raised when every offered accept was screened out (or filtered
    out by the caller's predicate). ``offered`` is how many accepts
    the server offered, so callers can log the shape of the failure."""

    def __init__(self, message, offered=0):
        super().__init__(message)
        self.offered = offered


def _extra_name(acc):
    extra = acc.get("extra") if isinstance(acc, dict) else getattr(acc, "extra", None)
    if isinstance(extra, dict):
        return extra.get("name")
    return getattr(extra, "name", None)


def _normalise(names):
    return {n.strip().lower() for n in names if isinstance(n, str) and n.strip()}


def is_blocked(acc, blocked_names=None):
    """True if this accept carries a blocked ``extra.name``."""
    blocked = BLOCKED_NAMES if blocked_names is None else _normalise(blocked_names)
    name = _extra_name(acc)
    return isinstance(name, str) and name.strip().lower() in blocked


def screen_accepts(accepts, blocked_names=None):
    """Split accepts into ``(usable, blocked)``, preserving order."""
    usable, blocked = [], []
    for acc in accepts:
        (blocked if is_blocked(acc, blocked_names) else usable).append(acc)
    return usable, blocked


def filter_accepts(accepts, blocked_names=None):
    """Return only the accepts a standard client can sign."""
    return screen_accepts(accepts, blocked_names)[0]


def select_accept(accepts, predicate=None, blocked_names=None):
    """Pick the first usable accept, optionally matching ``predicate``
    (e.g. preferred network or asset). Raises :class:`NoUsableAccepts`
    instead of returning an offer that would be rejected, or ``None``
    that a caller might sign by mistake."""
    accepts = list(accepts)
    usable = filter_accepts(accepts, blocked_names)
    if predicate is not None:
        usable = [a for a in usable if predicate(a)]
    if not usable:
        raise NoUsableAccepts(
            "no usable x402 accepts after accepts screen "
            f"({len(accepts)} offered); refusing to sign",
            offered=len(accepts),
        )
    return usable[0]
