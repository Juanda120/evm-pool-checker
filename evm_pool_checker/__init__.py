"""EVM Pool Checker — cek likuiditas pool DEX sebelum percaya harga chart."""

from .checker import PoolReport, check_pool

__all__ = ["PoolReport", "check_pool"]
__version__ = "1.0.0"
