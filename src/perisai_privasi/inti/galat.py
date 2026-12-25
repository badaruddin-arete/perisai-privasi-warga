"""Hierarki pengecualian yang dipakai seluruh paket."""

from __future__ import annotations


class GalatPerisai(Exception):
    """Akar semua galat yang sengaja dilempar oleh paket ini."""


class GalatKebijakan(GalatPerisai):
    """Berkas kebijakan rilis tidak sah.

    ``lokasi`` menunjuk kunci TOML yang bermasalah, misalnya
    ``kolom.umur.hierarki.lebar``.
    """

    def __init__(self, lokasi: str, pesan: str) -> None:
        self.lokasi = lokasi
        self.pesan = pesan
        super().__init__(f"{lokasi}: {pesan}")


class GalatData(GalatPerisai):
    """Data masukan tidak sesuai dengan kebijakan atau tidak dapat diproses."""


class GalatAnggaran(GalatPerisai):
    """Anggaran privasi (epsilon) tidak cukup untuk permintaan yang diajukan."""
