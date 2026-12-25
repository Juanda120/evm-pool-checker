import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evm_pool_checker.checker import (
    TokenSide,
    _addr_from_word,
    _decode_string,
    _uint,
    check_pool,
    verdict_for,
)


def test_decode_helpers():
    word = "0x" + "0" * 24 + "833589fcd6edb6e08f4c7c32d4f71b54bda02913"
    assert _addr_from_word(word) == "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
    assert _uint("0x" + "0" * 63 + "a") == 10
    # string ABI: offset + length + data "ARL"
    encoded = "0x" + f"{32:064x}{3:064x}" + "41524c" + "0" * 58
    assert _decode_string(encoded) == "ARL"


def test_verdict_pool_kosong():
    v = verdict_for(0.12, "USDC")
    assert "tidak bisa dijual" in v


def test_verdict_pool_sehat():
    assert "sehat" in verdict_for(250_000, "USDC")


def test_verdict_tanpa_sisi_quote():
    assert "cek manual" in verdict_for(None, None)


def test_alamat_pool_invalid_ditolak():
    try:
        check_pool("base", "bukan-alamat")
    except ValueError:
        pass
    else:
        raise AssertionError("seharusnya ValueError")


def test_token_side_balance():
    side = TokenSide("0x" + "1" * 40, "USDC", 6, 1_500_000)
    assert side.balance == 1.5
