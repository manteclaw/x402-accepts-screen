# x402-accepts-screen

A buyer-side screen for x402 payment offers. Before your client picks
an entry from a 402 response's `accepts` list and signs it, drop the
offers a standard client cannot actually sign — and fail clearly when
nothing usable remains, instead of signing an offer that will be
rejected at settlement.

## The trap

Batched-settlement offers carrying `extra.name == "GatewayWalletBatched"`
use long-lived (7-day) signatures. A standard client that signs one
gets rejected by the gateway, so a naive "take `accepts[0]`" buyer
breaks on sellers who list the batched offer first — even when a
perfectly usable exact-scheme offer is right behind it in the same
response. The fix is to screen by capability before selection, not to
retry after a failed settlement.

## Usage

```python
from x402_accepts_screen import select_accept, NoUsableAccepts

try:
    accept = select_accept(
        payment_required["accepts"],
        predicate=lambda a: a["network"] == "base",  # optional
    )
except NoUsableAccepts as e:
    log.warning("seller offered %d accepts, none signable", e.offered)
    raise
# sign `accept` with your usual x402 client
```

Accepts may be plain dicts (parsed JSON) or SDK objects with an
`extra` attribute. `filter_accepts` / `screen_accepts` are there if
you want the usable list (or the usable/blocked split) rather than a
single pick. Matching is case- and whitespace-insensitive.

## Extending the blocklist

The default blocklist is `{"gatewaywalletbatched"}` — offer types a
standard client cannot honour. When you find another, add its
`extra.name` (lowercase) to `BLOCKED_NAMES`, or pass
`blocked_names={...}` per call. Keep entries capability-based
("my client cannot sign this scheme") rather than vendor-based
("I dislike this facilitator"): the screen exists so signing never
starts on an offer that cannot settle.

Synthetic example accepts (usable / blocked / mixed / empty) are in
`examples/accepts.example.json` — no real payees or payloads.

## Tests

```sh
python3 -m unittest discover tests
```

Standard library only. MIT licensed.
