from __future__ import annotations

from typing import Any

import polars as pl
import pytest

from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.kebijakan import Kebijakan, baca_kebijakan
from perisai_privasi.inti.pemindai import Keparahan, ada_galat, pindai


def test_data_sintetis_bersih(warga: pl.DataFrame, kebijakan: Kebijakan) -> None:
    temuan = pindai(warga, kebijakan)
    assert not ada_galat(temuan)
    assert temuan == ()


def _kb(peran_x: str, nama_x: str = "x") -> Kebijakan:
    isi: dict[str, Any] = {
        "judul": "uji",
        "syarat": {"k": 2},
        "kolom": {
            "umur": {"peran": "kuasi", "hierarki": {"jenis": "interval", "lebar": [10]}},
            nama_x: {"peran": peran_x},
        },
    }
    return baca_kebijakan(isi)


@pytest.mark.parametrize(
    ("nilai", "jenis"),
    [
        (["3201011201900001", "3201011201900002", "-"], "NIK"),
        (["0812-3456-7890", "+62 813 1111 2222", "abc"], "nomor telepon seluler"),
        (["siti@contoh.id", "budi@contoh.id", "tidak ada"], "alamat surel"),
    ],
)
def test_pengenal_langsung_di_kolom_lain_ditolak(nilai: list[str], jenis: str) -> None:
    df = pl.DataFrame({"umur": ["20", "30", "40"], "x": nilai})
    temuan = pindai(df, _kb("lain"))
    assert ada_galat(temuan)
    assert jenis in temuan[0].pesan
    assert temuan[0].keparahan is Keparahan.GALAT


def test_kolom_identitas_tidak_dipindai() -> None:
    df = pl.DataFrame({"umur": ["20"], "x": ["3201011201900001"]})
    assert pindai(df, _kb("identitas")) == ()


def test_nama_kolom_mencurigakan() -> None:
    df = pl.DataFrame({"umur": ["20", "30"], "nama_ibu": ["A", "B"]})
    temuan = pindai(df, _kb("lain", "nama_ibu"))
    assert [t.keparahan for t in temuan] == [Keparahan.PERINGATAN]
    assert not ada_galat(temuan)


def test_kolom_lain_hampir_unik() -> None:
    df = pl.DataFrame({"umur": ["20"] * 60, "x": [f"kode-{i}" for i in range(60)]})
    temuan = pindai(df, _kb("lain"))
    assert len(temuan) == 1
    assert "hampir menunjuk satu rekaman" in temuan[0].pesan


def test_kolom_kosong_dilewati() -> None:
    df = pl.DataFrame({"umur": ["20"], "x": [None]}, schema={"umur": pl.String, "x": pl.String})
    assert pindai(df, _kb("lain")) == ()


def test_kolom_tidak_dinyatakan_atau_hilang() -> None:
    with pytest.raises(GalatData, match="kolom tanpa peran di kebijakan: y"):
        pindai(pl.DataFrame({"umur": ["1"], "x": ["a"], "y": ["b"]}), _kb("lain"))
    with pytest.raises(GalatData, match="tidak ada di data: x"):
        pindai(pl.DataFrame({"umur": ["1"]}), _kb("lain"))
