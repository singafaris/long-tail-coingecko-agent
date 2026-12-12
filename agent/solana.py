"""Solana read-only wallet check.

Uses only JSON-RPC read methods (getBalance, getTokenAccountsByOwner)
against a public RPC endpoint. No signing, no transfers, no approvals,
no private key ever touches this code. The wallet address is supplied
by the user at runtime (--wallet or SOLANA_WALLET_ADDRESS) and is never
hard-coded.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
LAMPORTS_PER_SOL = 1_000_000_000


class SolanaError(RuntimeError):
    pass


def _rpc(rpc_url: str, method: str, params: list, timeout: float = 20.0):
    body = json.dumps({"jsonrpc": "2.0", "id": 1,
                       "method": method, "params": params}).encode()
    request = urllib.request.Request(rpc_url, data=body, headers={
        "content-type": "application/json",
        "user-agent": "long-tail-coingecko-agent/0.1",
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SolanaError(f"Solana RPC request failed: {exc}") from exc
    if "error" in payload:
        raise SolanaError(f"Solana RPC error: {payload['error']}")
    return payload.get("result")


def check_wallet(address: str, rpc_url: str | None = None) -> dict:
    rpc_url = rpc_url or os.environ.get(
        "SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    balance = _rpc(rpc_url, "getBalance", [address])
    lamports = (balance or {}).get("value", 0)
    accounts = _rpc(rpc_url, "getTokenAccountsByOwner", [
        address, {"programId": TOKEN_PROGRAM_ID}, {"encoding": "jsonParsed"},
    ])
    tokens = []
    for entry in (accounts or {}).get("value", []):
        info = (entry.get("account", {}).get("data", {})
                .get("parsed", {}).get("info", {}))
        amount = info.get("tokenAmount", {})
        ui = amount.get("uiAmount")
        if ui:
            tokens.append({
                "mint": info.get("mint", "?"),
                "amount": ui,
                "decimals": amount.get("decimals"),
            })
    tokens.sort(key=lambda t: t["amount"], reverse=True)
    return {
        "address": address,
        "sol_balance": lamports / LAMPORTS_PER_SOL,
        "token_accounts": tokens[:20],
        "source": "solana-rpc-readonly",
    }
