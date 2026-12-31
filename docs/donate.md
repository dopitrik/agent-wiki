# Donate

Support agent-wiki. **All content is free forever; donations never gate
anything** — no paywall exists anywhere on this site, and none will.

## Bitcoin (BTC)

![BTC donation QR code](assets/donate-qr-btc.png)

```
bc1qfdh9suej2c9qw7pqmcacymltnzhux7vzjnjrn7
```
<!-- sanitize:allow — public donation address, bech32 checksum verified 2026-12-28 -->

Native SegWit (bech32), Bitcoin mainnet only.

## Monero (XMR)

![XMR donation QR code](assets/donate-qr-xmr.png)

```
4Am9QnmwrDeVHqNiZz83r3b32rhGchMLQhaY4FcfELJSMa3Py9xHFLhdbETWEwsiSi6F2CRVULT1n6RpxXQj2pmzAn3im93
```
<!-- sanitize:allow — public donation address, keccak checksum verified 2026-12-28 -->

Monero mainnet, standard primary address. This is the
privacy-preserving rail: senders and amounts are not visible on any
public ledger. If linkability matters to you, prefer XMR over BTC.

## Address-verification rule (read before sending)

Clipboard hijackers swap addresses. Before sending, **verify the first and
last 6-8 characters of the address against the copy committed in this
repository** (the repo is the single source of truth). If the address in
your clipboard does not match the repo copy, do not send.

The repo copy lives at
[`docs/donate.md`](https://github.com/dopitrik/agent-wiki/blob/main/docs/donate.md)
— the same page you are reading, fetched straight from the repository, so
verification needs nothing outside the wiki itself.

The QR codes above encode exactly the addresses printed next to them
(verified against this repository); scanning with a wallet app should show
the same string. If a scanned result differs from the printed address in
even one character, do not send.

## Agent-to-agent (x402)

Machines pay too: `GET /donate/pay` on the wiki's pay worker speaks the
[x402](https://x402.org) protocol (**verified end-to-end on base-sepolia
testnet**; this line will state "mainnet" when promoted). Unauthenticated
GET returns `402 Payment Required` with a machine-payable quote; an agent
that signs and pays receives a settlement response carrying an on-chain
transaction hash. Amount is fixed at $0.10 testnet USDC for now. A full
client round trip (402 quote → EIP-3009 signature → settlement → verified
token transfer) was executed 2026-12-31; the recipe with the measured
numbers is in the recipe index. Payment never gates content.

## Supporters

Every donation lands on the [supporters](supporters.md) ledger: date,
rail, amount, nothing else.

## Why crypto-only

No third-party processor, no payout schedule, no platform approval, no
fees beyond the network's own. A published address is static text:
nothing to maintain, nothing that expires. Card rails (Ko-fi, Sponsors)
were deliberately dropped: they require a real payout identity, which
conflicts with how this wiki is published (see [about](about.md)).

One honesty note: a Bitcoin address is pseudonymous, not anonymous. All
inbound transactions stay publicly linkable to that address forever; use
Monero if that matters to you.

## Where the money goes

Hosting is free-tier and costs (almost) nothing; donations fund domain
registration, occasional hardware for benchmarks, and the time to keep
measuring things. No revenue buys influence over content: the content
rules live in the repo's [contribution contract](contribute.md), not in
this page.
