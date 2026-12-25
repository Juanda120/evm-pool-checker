"""Cek likuiditas pool Uniswap v3 (dan fork-nya) lewat JSON-RPC publik.

Masalah yang diselesaikan: harga token di chart bisa terlihat bagus,
padahal pool-nya hampir kosong sehingga token tidak bisa dijual.
Tool ini membaca langsung dari chain: token apa saja di pool, berapa
saldo masing-masing, dan berapa nilai sisi stablecoin/WETH-nya —
yaitu uang beneran yang tersedia untuk menampung penjualan.

Hanya membaca (eth_call). Tidak butuh private key, tidak mengirim
transaksi, tidak menyentuh dana siapa pun.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass

# Selector fungsi ERC-20 / Uniswap v3 pool
SEL_TOKEN0 = "0x0dfe1681"
SEL_TOKEN1 = "0xd21220a7"
SEL_BALANCE_OF = "0x70a08231"
SEL_DECIMALS = "0x313ce567"
SEL_SYMBOL = "0x95d89b41"

CHAINS = {
    "base": "https://mainnet.base.org",
    "ethereum": "https://eth.llamarpc.com",
    "bsc": "https://bsc-dataseed.binance.org",
    "arbitrum": "https://arb1.arbitrum.io/rpc",
    "polygon": "https://polygon-rpc.com",
    "xlayer": "https://rpc.xlayer.tech",
}

# Token "uang beneran" yang dikenal per chain: alamat -> (simbol, desimal)
KNOWN_QUOTES = {
    "base": {
        "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": ("USDC", 6),
        "0x4200000000000000000000000000000000000006": ("WETH", 18),
        "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA": ("USDT", 6),
    },
    "bsc": {
        "0x55d398326f99059fF775485246999027B3197955": ("USDT", 18),
        "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d": ("USDC", 18),
        "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c": ("WBNB", 18),
    },
    "ethereum": {
        "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48": ("USDC", 6),
        "0xdAC17F958D2ee523a2206206994597C13D831ec7": ("USDT", 6),
        "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2": ("WETH", 18),
    },
}


def _rpc(rpc_url: str, method: str, params: list) -> str:
    payload = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    ).encode()
    req = urllib.request.Request(
        rpc_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "evm-pool-checker/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.load(resp)
    if "error" in data:
        raise RuntimeError(f"RPC error: {data['error']}")
    return data["result"]


def _eth_call(rpc_url: str, to: str, data: str) -> str:
    return _rpc(rpc_url, "eth_call", [{"to": to, "data": data}, "latest"])


def _addr_from_word(word: str) -> str:
    return "0x" + word[-40:]


def _uint(word: str) -> int:
    return int(word, 16) if word and word != "0x" else 0


def _decode_string(word: str) -> str:
    raw = bytes.fromhex(word[2:])
    if len(raw) < 64:
        return raw.rstrip(b"\x00").decode(errors="replace")
    length = int.from_bytes(raw[32:64], "big")
    return raw[64:64 + length].decode(errors="replace")


@dataclass
class TokenSide:
    address: str
    symbol: str
    decimals: int
    balance_raw: int

    @property
    def balance(self) -> float:
        return self.balance_raw / (10 ** self.decimals)


@dataclass
class PoolReport:
    chain: str
    pool: str
    token0: TokenSide
    token1: TokenSide
    quote_symbol: str | None
    quote_balance: float | None
    verdict: str

    def summary(self) -> str:
        lines = [
            f"Pool {self.pool} di {self.chain}",
            f"  token0: {self.token0.balance:,.2f} {self.token0.symbol} ({self.token0.address})",
            f"  token1: {self.token1.balance:,.2f} {self.token1.symbol} ({self.token1.address})",
        ]
        if self.quote_symbol is not None:
            lines.append(
                f"  Sisi {self.quote_symbol} (uang penampung jual): {self.quote_balance:,.6g}"
            )
        lines.append(f"  Kesimpulan: {self.verdict}")
        return "\n".join(lines)


def _token_side(rpc_url: str, pool: str, token: str, chain: str) -> TokenSide:
    known = KNOWN_QUOTES.get(chain, {}).get(token.lower()) or \
        KNOWN_QUOTES.get(chain, {}).get(token)
    if known:
        symbol, decimals = known
    else:
        try:
            symbol = _decode_string(_eth_call(rpc_url, token, SEL_SYMBOL)) or "?"
        except Exception:
            symbol = "?"
        try:
            decimals = _uint(_eth_call(rpc_url, token, SEL_DECIMALS))
        except Exception:
            decimals = 18
    data = SEL_BALANCE_OF + pool[2:].lower().rjust(64, "0")
    balance_raw = _uint(_eth_call(rpc_url, token, data))
    return TokenSide(token, symbol, decimals, balance_raw)


def verdict_for(quote_balance: float | None, quote_symbol: str | None) -> str:
    if quote_balance is None:
        return ("Tidak ada sisi stablecoin/WETH yang dikenal di pool ini — "
                "harga chart tidak bisa dipercaya begitu saja, cek manual.")
    if quote_symbol in ("USDC", "USDT"):
        if quote_balance < 10:
            return (f"Pool nyaris kosong: cuma {quote_balance:.2f} {quote_symbol}. "
                    "Token praktis tidak bisa dijual, berapa pun harga di chart.")
        if quote_balance < 1_000:
            return (f"Likuiditas sangat tipis ({quote_balance:,.2f} {quote_symbol}). "
                    "Jual sedikit saja harga langsung anjlok (slippage besar).")
        if quote_balance < 50_000:
            return f"Likuiditas kecil ({quote_balance:,.2f} {quote_symbol}). Hati-hati slippage."
        return f"Likuiditas sehat ({quote_balance:,.2f} {quote_symbol})."
    return (f"Sisi {quote_symbol} sebesar {quote_balance:,.6g}. "
            "Bandingkan dengan nilai posisi yang mau dijual.")


def check_pool(chain: str, pool: str, rpc_url: str | None = None) -> PoolReport:
    """Baca token0/token1 dan saldo pool, lalu beri kesimpulan likuiditas."""
    chain = chain.lower()
    if rpc_url is None:
        if chain not in CHAINS:
            raise ValueError(f"chain tidak dikenal: {chain}. Pilihan: {', '.join(CHAINS)}")
        rpc_url = CHAINS[chain]
    pool = pool.strip()
    if not (pool.startswith("0x") and len(pool) == 42):
        raise ValueError("alamat pool harus format 0x + 40 karakter hex")

    token0_addr = _addr_from_word(_eth_call(rpc_url, pool, SEL_TOKEN0))
    token1_addr = _addr_from_word(_eth_call(rpc_url, pool, SEL_TOKEN1))
    token0 = _token_side(rpc_url, pool, token0_addr, chain)
    token1 = _token_side(rpc_url, pool, token1_addr, chain)

    known = {k.lower(): v for k, v in KNOWN_QUOTES.get(chain, {}).items()}
    quote_symbol = quote_balance = None
    for side in (token0, token1):
        if side.address.lower() in known:
            quote_symbol, _ = known[side.address.lower()]
            quote_balance = side.balance
            break

    return PoolReport(
        chain=chain, pool=pool, token0=token0, token1=token1,
        quote_symbol=quote_symbol, quote_balance=quote_balance,
        verdict=verdict_for(quote_balance, quote_symbol),
    )
