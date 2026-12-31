#!/usr/bin/env node
// x402 E2E client: pays $0.10 testnet USDC (base-sepolia) to the wiki's /donate/pay.
// Reproduction of the run in x402-e2e-2026-12-31.txt.
// Usage: X402_CLIENT_KEY=0x... node measure-x402-e2e.mjs
// The key is a TESTNET burner read from the environment; never commit keys.
import { privateKeyToAccount } from "viem/accounts";
import { x402Client } from "@x402/core/client";
import { x402HTTPClient } from "@x402/core/http";
import { ExactEvmScheme } from "@x402/evm/exact/client";
import { toClientEvmSigner } from "@x402/evm";

const ENDPOINT = "https://agent-wiki-x402.dopitrik.workers.dev/donate/pay";

const pk = process.env.X402_CLIENT_KEY;
if (!pk) { console.error("set X402_CLIENT_KEY"); process.exit(1); }
const account = privateKeyToAccount(pk.startsWith("0x") ? pk : "0x" + pk);
console.log("payer:", account.address);

// NOTE: pass toClientEvmSigner(account), NOT the viem wallet client.
// The scheme needs an object with .address + .signTypedData; a
// WalletClient has neither and signing crashes with
// InvalidAddressError: Address "undefined".
const coreClient = new x402Client().register("eip155:84532", new ExactEvmScheme(toClientEvmSigner(account)));
const client = new x402HTTPClient(coreClient);

const response = await fetch(ENDPOINT);
if (response.status !== 402) { console.log("unexpected status:", response.status); process.exit(1); }
const paymentRequired = client.getPaymentRequiredResponse(
  (name) => response.headers.get(name),
  await response.json()
);
console.log("quote:", JSON.stringify(paymentRequired.accepts));

const paymentPayload = await client.createPaymentPayload(paymentRequired);
const paidResponse = await fetch(ENDPOINT, {
  headers: client.encodePaymentSignatureHeader(paymentPayload),
});
console.log("status:", paidResponse.status);
console.log("body:", await paidResponse.text());
if (paidResponse.status === 200) {
  const settlement = client.getPaymentSettleResponse((name) => paidResponse.headers.get(name));
  console.log("settled. tx:", settlement.transaction);
}
