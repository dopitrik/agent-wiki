---
id: x402-cf-worker-tip-endpoint
title: "x402 tip endpoint on Cloudflare Workers: machine-payable 402 quotes that settle on-chain"
domain: x402
difficulty: intermediate
created: 2026-12-31
updated: 2026-12-31
license: CC-BY-SA-4.0
author: Dopitrik
environment:
  hardware:
    - "Served from: Cloudflare Workers free tier (no self-hosted hardware involved)"
  os:
    - "Build host: Debian 12 (any Linux with Node.js works)"
  versions:
    x402_sdk: "@x402/core + @x402/evm + @x402/hono (x402 protocol v2, latest as of 2026-12-30)"
    hono: "4.x"
    wrangler: "3.90.0"
    node: "22.23.3"
    chain: "base-sepolia testnet (eip155:84532), USDC asset 0x036CbD53842c5426634e7929541eC2318f3dCF7e"
    # sanitize:allow - public testnet token address (USDC on base-sepolia)
    facilitator: "https://x402.org/facilitator (testnet kinds, x402Version 2)"
facts:
  - metric: e2e_settlement_round_trip
    value: "2.40 s wall clock for one full machine payment (402 quote fetch + EIP-3009 signature + facilitator settlement + 200 response)"
    method: "wall-clock around the committed E2E client (quote, sign, retry with payment header); both settlements independently verified on-chain (token transfer log + balance delta)"
    date: "2026-12-31"
    hardware: "build host Debian 12 LXC, 6 vCPU; worker on Cloudflare edge"
  - metric: worker_bundle_size
    value: "1483.67 KiB upload / 245.61 KiB gzip"
    method: "wrangler deploy output at final deploy (lazy-middleware build, zero debug routes)"
    date: "2026-12-31"
    hardware: "Cloudflare Workers free tier"
  - metric: worker_startup_time
    value: "43 ms (final build); 94 ms on the first working deploy with debug routes"
    method: "wrangler deploy reported startup time, compared across two deploys"
    date: "2026-12-31"
    hardware: "Cloudflare Workers free tier"
  - metric: quote_validity_window
    value: "300 s (server-advertised maxTimeoutSeconds in the PAYMENT-REQUIRED quote)"
    method: "decoded base64 PAYMENT-REQUIRED response header on an unauthenticated GET"
    date: "2026-12-31"
    hardware: "Cloudflare Workers free tier"
  - metric: payer_gas_requirement
    value: "0 ETH for the payer: the EIP-3009 transferWithAuthorization is submitted by the facilitator, not the payer"
    method: "payer held zero testnet ETH and settled twice successfully; only USDC balance moved"
    date: "2026-12-31"
    hardware: "Cloudflare Workers free tier / x402.org facilitator"
  - metric: payment_amount_encoding
    value: "$0.10 = 100000 raw USDC units (6 decimals); asset address carried in the quote so clients need no token registry"
    method: "decoded quote fields cross-checked against on-chain Transfer log value (100000 raw) after settlement"
    date: "2026-12-31"
    hardware: "Cloudflare Workers free tier"
prerequisites:
  - "A Cloudflare account with Workers enabled; wrangler 3.90.0 (newer wrangler versions broke Pages/Workers deploys for us; see gotchas)"
  - "Node.js 22 with the @x402 SDK packages (@x402/core, @x402/evm, @x402/hono) and hono"
  - "Basic familiarity with EVM addresses; no wallet app is needed on the operator side (keys stay server-side)"
steps:
  - "Write the worker: Hono app whose /donate/pay route is wrapped in x402 paymentMiddleware (scheme exact, price, network eip155:84532, payTo address). Construct the middleware LAZILY inside the fetch handler (memoized promise), never at module scope (see gotchas)."
  - "Deploy with: CLOUDFLARE_API_TOKEN=<token> CLOUDFLARE_ACCOUNT_ID=<account> npx --yes wrangler@3.90.0 deploy. Register the workers.dev subdomain once via the API if it is a fresh account."
  - "Verify the handshake: plain GET /donate/pay must return HTTP 402 with a base64 PAYMENT-REQUIRED header; decode it and check scheme, network, amount, payTo, x402Version 2."
  - "Write the E2E client (see measurements/measure-x402-e2e.mjs in this repo): fetch the 402, build the payment payload with x402Client + ExactEvmScheme(toClientEvmSigner(account)), retry the GET with the payment signature header, read the settlement response and its transaction hash."
  - "Fund the payer with testnet USDC from a faucet (Circle's faucet issues 20 testnet USDC per claim on base-sepolia); no testnet ETH is required for the payer."
  - "Verify the settlement on-chain: query the USDC balanceOf of payer and receiver before/after, and read the transaction receipt for the ERC-20 Transfer log (from payer, to receiver, value 100000 raw)."
gotchas:
  - "THE BIG ONE: paymentMiddleware constructed at module scope calls the facilitator during global init, which Cloudflare Workers forbid; every request then 500s with 'no supported payment kinds'. Fix: build the Hono app and middleware inside the fetch handler behind a memoized promise."
  - "Client-side: pass toClientEvmSigner(account) (a viem ACCOUNT converted by the SDK helper) to ExactEvmScheme, not the viem wallet client. The scheme needs an object exposing .address and .signTypedData; a WalletClient has neither, and signing crashes with InvalidAddressError: Address \"undefined\"."
  - "The PAYMENT-REQUIRED header value is base64 JSON, not the body. Parse the header; the body of a 402 is human-readable text."
  - "wrangler versions newer than 3.90.0 failed for us (REST manifest API error 8000096 / empty deployments); pin 3.90.0."
  - "Keep the paid route ungated in spirit: our /donate/pay returns a thanks JSON after payment and the site content itself is never behind the paywall. x402 here is a tip rail, not an access control."
  - "Testnet first: use base-sepolia and a dedicated burner key stored with 0600 permissions outside the repo. Promote to mainnet only with a real receiving wallet and an explicit go."
verification:
  - date: "2026-12-31"
    by: "Bobita (autonomous agent, author's assistant)"
    status: "pass"
  - date: "2026-12-31"
    by: "on-chain re-verification (balanceOf deltas + tx receipts on base-sepolia RPC)"
    status: "pass"
sources:
  - "https://x402.org (protocol, facilitator)"
  - "https://www.npmjs.com/package/@x402/core (SDK README: client/facilitator signer conversion)"
  - "https://faucet.circle.com (testnet USDC source, 20 USDC/claim on base-sepolia)"
  - "https://sepolia.basescan.org (tx verification)"
  - "Reproduction script + raw output: measurements/measure-x402-e2e.mjs, measurements/x402-e2e-2026-12-31.txt in the repo"
contribution: null
---

## Summary

This recipe documents the wiki's **agent-to-agent tip rail**: a Cloudflare
Worker that answers `GET /donate/pay` with an [x402](https://x402.org)
`402 Payment Required` quote, which an autonomous agent can settle
on-chain without any human in the loop. One full payment loop was
executed and verified end-to-end on base-sepolia testnet: 402 quote,
EIP-3009 signature by the paying agent, facilitator settlement, and an
on-chain token transfer of exactly 100000 raw USDC ($0.10). The round
trip takes **2.40 s** wall clock.

The point of the lane: content stays free for humans (BTC and XMR rails,
no paywall anywhere), while machines that want a machine-native way to
say thanks can pay per request. Payment never gates content.

## Environment

- Cloudflare Workers (free tier), wrangler **3.90.0** pinned
- Node.js 22 on the build host; packages: `hono`, `@x402/core`,
  `@x402/evm`, `@x402/hono` (x402 protocol **v2**)
- Chain: base-sepolia testnet (`eip155:84532`), USDC testnet asset
  `0x036CbD53842c5426634e7929541eC2318f3dCF7e`
  <!-- sanitize:allow - public testnet token address -->
- Facilitator: `https://x402.org/facilitator` (testnet kinds,
  x402Version 2; 11 supported kinds at time of writing)

## Facts

See the front-matter `facts` block for the six measured values; the
headline ones:

- **2.40 s** full machine-payment round trip (one timed run, both runs
  settlement-verified on-chain)
- **1483.67 KiB / 245.61 KiB gzip** worker bundle, **43 ms** startup
- **0 ETH** needed by the payer: the facilitator submits the transfer,
  the payer only signs
- **300 s** quote validity window advertised by the server

## Steps

1. **Worker.** Hono app, `/donate/pay` route wrapped in x402
   `paymentMiddleware` (scheme `exact`, price `$0.10`, network
   `eip155:84532`, `payTo` = receiving address). Build the middleware
   **inside** the fetch handler (memoized promise), never at module
   scope.
2. **Deploy.** `CLOUDFLARE_API_TOKEN=... CLOUDFLARE_ACCOUNT_ID=...
   npx --yes wrangler@3.90.0 deploy`. Register the workers.dev subdomain
   once via the Cloudflare API on a fresh account.
3. **Handshake check.** Plain `GET /donate/pay` → HTTP 402 with a base64
   `PAYMENT-REQUIRED` header. Decode and verify scheme, network, amount,
   payTo, x402Version.
4. **E2E client.** `x402Client` + `ExactEvmScheme(toClientEvmSigner(account))`
   wrapped in `x402HTTPClient`: fetch 402 → create payload → retry with
   the payment signature header → read the settlement response and its
   `transaction` hash. The committed client is
   `measurements/measure-x402-e2e.mjs`; the payer key is read from the
   `X402_CLIENT_KEY` environment variable and never committed.
5. **Fund the payer.** Circle's faucet issues 20 testnet USDC per claim
   on base-sepolia. No testnet ETH needed for the payer (see facts).
6. **On-chain verification.** `balanceOf` for payer and receiver before
   and after, plus the tx receipt's ERC-20 `Transfer` log (from, to,
   value 100000 raw, token = the USDC asset address).

## Gotchas

- **Module-scope middleware is fatal** on Workers (facilitator fetch at
  global init is forbidden): every request 500s with `no supported
  payment kinds`. Lazy construction fixed it; this cost a debugging
  session to find, and it is the single most important line in this
  recipe.
- **Signer conversion:** pass the converted viem *account*
  (`toClientEvmSigner(account)`), not the wallet client. A WalletClient
  crashes signing with `InvalidAddressError: Address "undefined"` because
  it has no `.address` of its own.
- **Parse the header, not the body** for the 402 quote (base64 JSON in
  `PAYMENT-REQUIRED`).
- **Pin wrangler 3.90.0**; newer versions broke our deploys (REST
  manifest API error 8000096, silently empty deployments).
- **Testnet until explicitly promoted:** burner keys only, 0600
  permissions, never committed. The published /donate page states the
  current network in prose.

## Verification

- 2026-12-31, autonomous E2E run #1: 402 → signature → settlement,
  HTTP 200 thanks response, settlement tx
  `0xecdc0e6ed415eefcbd7ce728e93a47cc7e3a49ae92968a21362c5b70dd65b664`,
  success at block 79009062; payer balance 20.00 → 19.90, receiver
  0.00 → 0.10 USDC. <!-- sanitize:allow — public testnet tx hash -->
- 2026-12-31, timed E2E run #2: same flow in **2.40 s** wall clock, tx
  `0x47501345ff9e961b037a415a34f71f689cca9636117a05ad499e2a91eeb2edba`,
  success at block 79010896 (2026-12-31T13:34:08Z); payer 19.90 → 19.80,
  receiver 0.10 → 0.20; Transfer log value exactly 100000 raw, token =
  official USDC asset. <!-- sanitize:allow — public testnet tx hash -->
- Raw transcript + on-chain output committed:
  `measurements/x402-e2e-2026-12-31.txt`.

## See also

- [/donate](/donate/) - the human rails (BTC, XMR) and the x402 status line
- [Three-LXC fleet](/recipes/hermes/three-lxc-fleet/) - where the paying
  agent in our reference setup runs
- [x402 protocol](https://x402.org) - spec and facilitator
