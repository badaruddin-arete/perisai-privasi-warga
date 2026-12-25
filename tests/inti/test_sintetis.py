from __future__ import annotations

import random
from typing import TYPE_CHECKING

import polars as pl
import pytest

from perisai_privasi.inti.sintetis import DESA, buat_warga

if TYPE_CHECKING:
    from perisai_privasi.inti.kebijakan import Kebijakan


def test_dapat_diulang_dan_berwilayah_rekaan(kebijakan: Kebijakan) -> None:
    a = buat_warga(300, random.Random(3))
    b = buat_warga(300, random.Random(3))
    assert a.equals(b)
    assert a.columns == [k.nama for k in kebijakan.kolom]
    assert a.get_column("nik").str.contains(r"^9901\d{12}$").all()
    assert a.get_column("kode_wilayah").str.starts_with("99.").all()
    assert set(a.get_column("kode_wilayah").unique()) <= {d[0] for d in DESA}
    assert a.get_column("nomor_hp").str.starts_with("0800").all()
    for kolom in ("kondisi_kesehatan", "jenis_bantuan"):
        domain = kebijakan.cari(kolom).domain or ()
        assert set(a.get_column(kolom).unique()) <= set(domain)
    assert a.get_column("jumlah_anggota_keluarga").cast(pl.Int64).is_between(1, 9).all()


def test_jumlah_harus_positif() -> None:
    with pytest.raises(ValueError, match="positif"):
        buat_warga(0, random.Random(0))
