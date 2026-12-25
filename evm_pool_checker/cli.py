"""Antarmuka baris perintah EVM Pool Checker."""

from __future__ import annotations

import argparse
import sys

from .checker import CHAINS, check_pool


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="evm-pool-checker",
        description="Cek likuiditas asli pool DEX (Uniswap v3 & fork) langsung dari chain.",
    )
    parser.add_argument("pool", help="alamat kontrak pool (0x...)")
    parser.add_argument("-c", "--chain", default="base", choices=sorted(CHAINS),
                        help="chain tempat pool berada (default: base)")
    parser.add_argument("--rpc", default=None,
                        help="URL RPC kustom (mengabaikan --chain)")
    args = parser.parse_args(argv)
    try:
        report = check_pool(args.chain, args.pool, rpc_url=args.rpc)
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # jaringan/RPC tidak terjangkau
        print(f"Gagal menghubungi RPC: {exc}", file=sys.stderr)
        return 1
    print(report.summary())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
