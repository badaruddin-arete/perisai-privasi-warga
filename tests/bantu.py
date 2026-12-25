"""Pembantu bersama untuk pengujian."""

from __future__ import annotations

from typing import Any

from perisai_privasi.inti.kebijakan import Kebijakan, baca_kebijakan


def kebijakan_kecil(**syarat: Any) -> Kebijakan:
    """Kebijakan tiga kuasi (umur, kelamin, desa) dan satu kolom sensitif."""
    return baca_kebijakan(
        {
            "judul": "uji",
            "syarat": {"k": 2, **syarat},
            "kolom": {
                "nama": {"peran": "identitas"},
                "umur": {"peran": "kuasi", "hierarki": {"jenis": "interval", "lebar": [5, 10]}},
                "kelamin": {"peran": "kuasi", "hierarki": {"jenis": "tekan"}},
                "desa": {
                    "peran": "kuasi",
                    "hierarki": {"jenis": "segmen", "simpan": [1]},
                    "domain": ["A.1", "A.2", "B.1"],
                },
                "sakit": {"peran": "sensitif", "domain": ["x", "y", "z"]},
            },
        }
    )
