# EVM Pool Checker

Cek **likuiditas asli** pool DEX (Uniswap v3 dan fork-nya) langsung dari
blockchain, sebelum percaya harga di chart.

## Masalahnya

Token baru sering terlihat berharga di chart — misalnya "$0,20 per token,
posisi saya bernilai $200" — padahal pool-nya hampir kosong. Sisi
stablecoin/WETH di pool cuma berisi beberapa sen, jadi token itu
**praktis tidak bisa dijual** berapa pun harga yang ditampilkan chart.
Harga chart dihitung dari rasio cadangan pool, bukan dari uang yang
benar-benar tersedia untuk menampung penjualanmu.

Tool ini membaca langsung dari chain lewat JSON-RPC publik:

- token0 dan token1 di pool beserta simbolnya,
- saldo masing-masing token di dalam pool,
- berapa besar sisi stablecoin/WETH (uang penampung jual),
- kesimpulan sederhana: pool kosong, tipis, atau sehat.

Hanya membaca (`eth_call`). **Tidak butuh private key, tidak mengirim
transaksi, tidak menyentuh dana siapa pun.** Murni Python standar,
tanpa dependensi eksternal.

## Cara pakai

Butuh Python 3.10+:

```bash
# Pool di Base (default)
python3 -m evm_pool_checker.cli 0xALAMAT_POOL

# Chain lain: ethereum, bsc, arbitrum, polygon, xlayer
python3 -m evm_pool_checker.cli -c bsc 0xALAMAT_POOL

# RPC sendiri
python3 -m evm_pool_checker.cli --rpc https://rpc.example.com 0xALAMAT_POOL
```

Contoh keluaran untuk pool yang nyaris kosong:

```
Pool 0xBE1c...9b72 di base
  token0: 3498699 ARL (0xde91...)
  token1: 0.121503 USDC (0x8335...)
  Sisi USDC (uang penampung jual): 0.121503
  Kesimpulan: Pool nyaris kosong: cuma 0.12 USDC. Token praktis
  tidak bisa dijual, berapa pun harga di chart.
```

## Chain yang didukung

Base, Ethereum, BNB Smart Chain, Arbitrum, Polygon, dan X Layer
(RPC publik bawaan, bisa diganti dengan `--rpc`).

## Struktur proyek

```
evm-pool-checker/
├── evm_pool_checker/
│   ├── __init__.py
│   ├── checker.py   # logika baca pool + kesimpulan likuiditas
│   └── cli.py       # antarmuka baris perintah
├── tests/
│   └── test_checker.py
├── LICENSE
└── README.md
```

## Tes

```bash
python3 -m pytest tests/ -q
```

## Lisensi

MIT — bebas dipakai, diubah, dan dibagikan.

> Catatan: tool ini alat bantu cek, bukan nasihat keuangan. Likuiditas
> bisa berubah kapan saja; selalu verifikasi ulang sebelum transaksi.
