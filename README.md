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

## Fixture set (2027-01-01)

Dated synthetic fixture set:
[`fixtures/accepts-screen-fixtures-2027-01-01.json`](fixtures/accepts-screen-fixtures-2027-01-01.json)
— 12 cases, no real payees, assets, or payment payloads. Each
case names its **deciding field** and the expected screen/select result
(usable/blocked split plus selected index, or refusal with the offered
count), and `tests/test_fixtures.py` runs every case against the library.

| Case | Deciding field | Expected |
|---|---|---|
| `gatewaywalletbatched-blocked-first` | `extra.name` | select accepts[1] |
| `blocked-name-case-whitespace-variant` | `extra.name` | select accepts[1] |
| `first-usable-order-preserved` | `accepts order (index)` | select accepts[0] |
| `predicate-cap` | `amount (caller predicate)` | select accepts[2] |
| `cheaper-second-not-chosen` | `accepts order (index), not amount` | select accepts[0] |
| `expiry-via-predicate` | `expiresAt (caller predicate)` | select accepts[1] |
| `payto-case-exact-match` | `payTo (caller predicate, case-sensitive)` | select accepts[1] |
| `intro-second-accept` | `extra.intro (caller predicate)` | select accepts[1] |
| `missing-extra-usable` | `extra.name (absent)` | select accepts[0] |
| `empty-refusal` | `accepts (empty list)` | refuse (offered=0) |
| `blocked-only-refusal` | `extra.name` | refuse (offered=1) |
| `predicate-no-match-refusal` | `amount (caller predicate)` | refuse (offered=1) |

Fields marked *caller predicate* are decided by the `predicate=` you pass
to `select_accept`, not by the screen itself: the screen decides only on
`extra.name` and list order. In particular it does not check expiry, does
not normalise `payTo` case, does not price-sort (a cheaper or intro-priced
second entry is not auto-chosen), and refuses rather than signing when
nothing usable remains.

## Tests

```sh
python3 -m unittest discover tests
```

Standard library only. MIT licensed.
